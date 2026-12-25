"""Exercise the real benchmark operation registry in an independent worker.

Inference is deterministic and local to this verifier; no provider is called.
"""
from __future__ import annotations

import multiprocessing
import os
from pathlib import Path
import tempfile
import time
from datetime import datetime, timezone
from uuid import uuid4

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import make_url


class FakeDatasetRegistry:
    def load(self, name, version=None):
        from app.datasets.dataset import Dataset
        from app.datasets.models import DatasetExample
        return Dataset(name=name, version=version or "1.0", examples=[
            DatasetExample(input="capital?", expected_output="Paris", metadata={"case_id": "case-1"}),
            DatasetExample(input="capital again?", expected_output="Paris", metadata={"case_id": "case-2"}),
        ])


class FakeGateway:
    def __init__(self, count_path=None):
        self.count_path = count_path

    def generate_with_context(self, prompt, model=None, provider=None, **kwargs):
        if self.count_path:
            Path(self.count_path).open("a", encoding="utf-8").write(prompt + "\n")
        from app.models.gateway import GatewayResult
        from app.models.result import GenerationResult
        return GatewayResult(
            generation=GenerationResult(text="Paris", model=model or "fake-model", provider=provider or "fake", latency_ms=1.0, prompt_tokens=2, completion_tokens=1, total_tokens=3, finish_reason="stop"),
            run_id=f"fake-run-{uuid4().hex}", trace_id=f"fake-trace-{uuid4().hex}",
        )


def worker_process(database_url: str, count_path: str, crash_after_checkpoint: bool):
    os.environ.update({"LLMOPS_DATABASE_URL": database_url, "LLMOPS_PERSISTENCE_BACKEND": "postgresql", "LLMOPS_JOB_BACKEND": "postgresql", "PYTHONPATH": os.getcwd()})
    from app.api.dependencies import ApplicationContainer
    from app.worker import DurableWorker
    from app.persistence.execution_repositories import SqlCaseCheckpointRepository
    original_put = SqlCaseCheckpointRepository.put
    writes = {"count": 0}
    def put(self, *args, **kwargs):
        original_put(self, *args, **kwargs)
        writes["count"] += 1
        if crash_after_checkpoint and writes["count"] == 1:
            os._exit(42)
    SqlCaseCheckpointRepository.put = put
    worker = DurableWorker(worker_id=("runner-crash-worker" if crash_after_checkpoint else "runner-recovery-worker"), once=True)
    worker.container = ApplicationContainer(gateway=FakeGateway(None if crash_after_checkpoint else count_path), dataset_registry=FakeDatasetRegistry(), database=worker.database)
    worker.container.initialize = lambda: None
    claim = worker.manager.claim_next(worker.worker_id)
    if claim is None:
        raise RuntimeError("worker could not claim the synthetic benchmark job")
    worker._execute(claim)
    worker.manager.stop_worker(worker.worker_id)
    worker.database.close()


def main() -> int:
    source = make_url(os.environ["LLMOPS_DATABASE_URL"])
    database_name = f"llmops_phase4e_runner_{uuid4().hex[:12]}"
    admin = create_engine(source.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f'CREATE DATABASE "{database_name}"'))
    admin.dispose()
    database_url = source.set(database=database_name).render_as_string(hide_password=False)
    os.environ["LLMOPS_DATABASE_URL"] = database_url
    from app.core import config as config_module
    from importlib import reload
    reload(config_module)
    command.upgrade(Config("alembic.ini"), "head")

    from app.api.durable_jobs import DurableJobManager
    from app.persistence.database import Database
    from app.persistence.models import CaseCheckpointRow, OperationResultCaseRow, OperationResultRow
    database = Database(config_module.settings)
    manager = DurableJobManager(database, worker_id="api")
    job, duplicate = manager.submit_operation("benchmark", {"dataset_name": "synthetic", "models": [{"provider": "fake", "model": "fake-model"}], "threshold": 0.0})
    assert not duplicate
    count_path = str(Path(tempfile.gettempdir()) / f"phase4e-recovery-{uuid4().hex}.txt")
    process = multiprocessing.get_context("spawn").Process(target=worker_process, args=(database_url, count_path, True))
    process.start()
    process.join(timeout=60)
    if process.is_alive():
        process.terminate()
        process.join()
    print(f"crash_worker_exit={process.exitcode}", flush=True)
    final = manager.get(job.job_id)
    with database.session() as session:
        from app.persistence.models import JobRow
        row = session.get(JobRow, job.job_id)
        assert row is not None and row.status == "running", row
        row.lease_expires_at = manager._now()
    assert manager.recover_expired() == 1
    recovery = multiprocessing.get_context("spawn").Process(target=worker_process, args=(database_url, count_path, False))
    recovery.start()
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        final = manager.get(job.job_id)
        if final.status in {"succeeded", "failed", "cancelled", "recovery_required"}:
            break
        time.sleep(0.1)
    recovery.join(timeout=5)
    if recovery.is_alive():
        recovery.terminate()
        recovery.join()
    assert final is not None and final.status == "succeeded", final
    with database.session() as session:
        aggregate = session.scalar(select(OperationResultRow).where(OperationResultRow.job_id == job.job_id))
        cases = session.execute(select(OperationResultCaseRow).where(OperationResultCaseRow.job_id == job.job_id)).scalars().all()
        checkpoints = session.execute(select(CaseCheckpointRow).where(CaseCheckpointRow.job_id == job.job_id)).scalars().all()
        assert aggregate is not None and aggregate.status == "succeeded"
        assert len(cases) == 2 and len(checkpoints) == 2
        assert aggregate.metrics["aggregate_score"] == 1.0
    assert Path(count_path).read_text(encoding="utf-8").count("\n") == 1
    database.close()
    print(f"database={database_name}")
    print("operation_registry=verified worker=independent checkpoint_cases=2 domain_cases=2 aggregate=verified")
    return 0


if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
