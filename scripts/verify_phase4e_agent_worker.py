"""Verify durable agent checkpoint recovery with two independent workers.

The verifier creates a uniquely named PostgreSQL database, uses a deterministic
fake gateway, kills the first worker after a committed tool step, and lets a
second worker finish from that checkpoint. It never drops the database.
"""
from __future__ import annotations

import multiprocessing
import os
import time
from uuid import uuid4

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import make_url


class FakeGateway:
    def __init__(self, responses):
        self.responses = iter(responses)

    def generate_with_context(self, prompt, model=None, provider=None, **kwargs):
        from app.models.gateway import GatewayResult
        from app.models.result import GenerationResult
        return GatewayResult(
            generation=GenerationResult(text=next(self.responses), model=model or "fake-model", provider=provider or "fake", latency_ms=1.0, finish_reason="stop"),
            run_id=f"generation-{uuid4().hex}", trace_id=f"generation-trace-{uuid4().hex}",
        )


def worker_process(database_url: str, worker_id: str, crash: bool) -> None:
    os.environ.update({"LLMOPS_DATABASE_URL": database_url, "LLMOPS_PERSISTENCE_BACKEND": "postgresql", "LLMOPS_JOB_BACKEND": "postgresql", "PYTHONPATH": os.getcwd()})
    from app.agent.factory import build_agent_runtime
    from app.api.dependencies import ApplicationContainer
    from app.persistence.execution_repositories import SqlCaseCheckpointRepository
    from app.worker import DurableWorker

    worker = DurableWorker(worker_id=worker_id, once=True)
    responses = ['TOOL_CALL {"tool_name":"calculator","arguments":{"expression":"2+2"}}'] if crash else ["FINAL The answer is 4."]
    worker.container = ApplicationContainer(gateway=FakeGateway(responses), database=worker.database)
    worker.container.agent_runtime = build_agent_runtime(worker.container.gateway)
    worker.container.initialize = lambda: None
    if crash:
        original = SqlCaseCheckpointRepository.put_latest
        writes = {"count": 0}
        def crash_after_checkpoint(self, *args, **kwargs):
            original(self, *args, **kwargs)
            writes["count"] += 1
            if writes["count"] == 1:
                os._exit(42)
        SqlCaseCheckpointRepository.put_latest = crash_after_checkpoint
    claim = worker.manager.claim_next(worker.worker_id)
    if claim is None:
        raise RuntimeError("agent worker could not claim the synthetic job")
    worker._execute(claim)
    worker.manager.stop_worker(worker.worker_id)
    worker.database.close()


def main() -> int:
    from app.core import config as config_module
    source = make_url(config_module.settings.database_url)
    if not source.drivername.startswith("postgresql"):
        raise RuntimeError("LLMOPS_DATABASE_URL must target PostgreSQL")
    database_name = f"llmops_phase4e_agent_{uuid4().hex[:12]}"
    admin = create_engine(source.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f'CREATE DATABASE "{database_name}"'))
    admin.dispose()
    database_url = source.set(database=database_name).render_as_string(hide_password=False)
    os.environ["LLMOPS_DATABASE_URL"] = database_url
    from importlib import reload
    reload(config_module)
    command.upgrade(Config("alembic.ini"), "head")

    from app.api.durable_jobs import DurableJobManager
    from app.persistence.database import Database
    from app.persistence.models import AgentExecutionRow, AgentStepRow, CaseCheckpointRow, JobRow
    database = Database(config_module.settings)
    manager = DurableJobManager(database, worker_id="agent-api")
    job, duplicate = manager.submit_operation("agent", {"task": "calculate 2+2", "model": "fake-model", "provider": "fake", "allowed_tools": ["calculator"], "options": {}})
    assert not duplicate

    first = multiprocessing.get_context("spawn").Process(target=worker_process, args=(database_url, "agent-crash-worker", True))
    first.start(); first.join(timeout=30)
    assert first.exitcode == 42, first.exitcode
    with database.session() as session:
        row = session.get(JobRow, job.job_id)
        assert row is not None and row.status == "running"
        row.lease_expires_at = manager._now()
    assert manager.recover_expired() == 1

    second = multiprocessing.get_context("spawn").Process(target=worker_process, args=(database_url, "agent-recovery-worker", False))
    second.start()
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        final = manager.get(job.job_id)
        if final.status in {"succeeded", "failed", "cancelled", "recovery_required"}:
            break
        time.sleep(0.1)
    second.join(timeout=5)
    if second.is_alive():
        second.terminate(); second.join()
    assert final.status == "succeeded", final
    with database.session() as session:
        execution = session.scalar(select(AgentExecutionRow).where(AgentExecutionRow.job_id == job.job_id))
        steps = session.execute(select(AgentStepRow).where(AgentStepRow.execution_id == execution.execution_id)).scalars().all()
        checkpoints = session.execute(select(CaseCheckpointRow).where(CaseCheckpointRow.job_id == job.job_id)).scalars().all()
        assert execution.final_output == "The answer is 4."
        assert sum(step.tool_name == "calculator" for step in steps) == 1
        assert len(checkpoints) == 1
    database.close()
    print(f"isolated_database={database_name}")
    print("agent_checkpoint=verified restart_recovery=verified no_duplicate_tool_step=verified trajectory=verified")
    return 0


if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
