from __future__ import annotations

from datetime import timedelta
import multiprocessing
import os
import subprocess
import sys
import time
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, text

from app.api.durable_jobs import DurableIdempotencyConflict, DurableJobManager
from app.api.main import create_app
from app.core.config import Settings
from app.persistence.database import Database
from app.persistence.models import Base
from app.persistence.models import JobRow


def _sqlite_manager(tmp_path):
    database = Database(Settings(database_url=f"sqlite:///{tmp_path / 'jobs.db'}"))
    Base.metadata.create_all(database.engine)
    return database, DurableJobManager(database, worker_id="test", max_queue=20)


def _cleanup_postgres_synthetic(database):
    with database.session() as session:
        session.execute(text("DELETE FROM job_idempotency WHERE job_id IN (SELECT job_id FROM jobs WHERE operation_type = 'synthetic')"))
        session.execute(delete(JobRow).where(JobRow.operation_type == "synthetic"))


def _duplicate_submit_process(url, barrier, queue, key):
    database = Database(Settings(database_url=url))
    manager = DurableJobManager(database, worker_id=f"submitter-{os.getpid()}", max_queue=20)
    try:
        barrier.wait()
        job, duplicate = manager.submit_operation("synthetic", {"value": "same"}, idempotency_key=key, scope="process-race")
        queue.put((job.job_id, duplicate, None))
    except Exception as exc:
        queue.put((None, False, type(exc).__name__))
    finally:
        database.close()


def test_durable_submission_idempotency_state_machine_and_events(tmp_path):
    database, manager = _sqlite_manager(tmp_path)
    try:
        job, duplicate = manager.submit_operation("synthetic", {"value": 1}, idempotency_key="same", scope="test")
        assert not duplicate
        same, duplicate = manager.submit_operation("synthetic", {"value": 1}, idempotency_key="same", scope="test")
        assert duplicate and same.job_id == job.job_id
        with pytest.raises(DurableIdempotencyConflict):
            manager.submit_operation("synthetic", {"value": 2}, idempotency_key="same", scope="test")
        claim = manager.claim_next("worker-a")
        assert claim and claim.job_id == job.job_id
        assert manager.update_progress(claim, 0.5, completed_steps=1)
        assert manager.complete(claim, {"value": 1})
        assert manager.complete(claim, {"value": 2}) is False
        assert manager.get(job.job_id).status == "succeeded"
        events, terminal = manager.events_since(job.job_id)
        assert terminal
        assert [item["event"] for item in events] == ["submitted", "claimed", "started", "progress", "completed"]
    finally:
        database.close()


def test_stale_owner_cannot_complete_newer_generation(tmp_path):
    database, manager = _sqlite_manager(tmp_path)
    try:
        job, _ = manager.submit_operation("synthetic", {"steps": 1})
        first = manager.claim_next("worker-a")
        assert first
        with database.session() as session:
            row = session.get(__import__("app.persistence.models", fromlist=["JobRow"]).JobRow, job.job_id)
            row.lease_expires_at = manager._now() - timedelta(seconds=1)
        assert manager.recover_expired() == 1
        second = manager.claim_next("worker-b")
        assert second and second.ownership_generation > first.ownership_generation
        assert manager.complete(first, {"stale": True}) is False
        assert manager.complete(second, {"fresh": True}) is True
    finally:
        database.close()


def test_queued_cancellation_is_terminal_and_not_claimable(tmp_path):
    database, manager = _sqlite_manager(tmp_path)
    try:
        job, _ = manager.submit_operation("synthetic", {"steps": 2})
        cancelled = manager.cancel(job.job_id)
        assert cancelled.status == "cancelled"
        assert manager.claim_next("worker") is None
    finally:
        database.close()


def test_retry_waiting_is_persistent_and_bounded(tmp_path):
    database, manager = _sqlite_manager(tmp_path)
    try:
        job, _ = manager.submit_operation("synthetic", {"value": "retry"}, max_attempts=2)
        claim = manager.claim_next("worker")
        assert claim
        assert manager.fail(claim, "provider_timeout", "temporary", retry=True)
        view = manager.get(job.job_id)
        assert view.status == "retry_waiting"
        assert manager.claim_next("worker-2") is None
        with database.session() as session:
            row = session.get(__import__("app.persistence.models", fromlist=["JobRow"]).JobRow, job.job_id)
            row.available_at = manager._now() - timedelta(seconds=1)
        retry = manager.claim_next("worker-2")
        assert retry and retry.attempt_number == 2
        assert manager.fail(retry, "invalid_request", "permanent", retry=False)
        assert manager.get(job.job_id).status == "failed"
    finally:
        database.close()


def test_running_cancellation_is_cooperative_and_not_false_success(tmp_path):
    database, manager = _sqlite_manager(tmp_path)
    try:
        job, _ = manager.submit_operation("synthetic", {"steps": 2})
        claim = manager.claim_next("worker")
        assert claim
        manager.cancel(job.job_id)
        assert manager.is_cancelled(claim)
        assert manager.complete(claim, {"completed": True})
        assert manager.get(job.job_id).status == "cancelled"
    finally:
        database.close()


def test_api_submission_uses_durable_manager_contract(tmp_path):
    database, manager = _sqlite_manager(tmp_path)
    payload = {"input_text": "2+2", "expected_output": "4", "model": "test", "provider": "ollama"}
    try:
        with TestClient(create_app()) as client:
            client.app.state.jobs = manager
            first = client.post("/api/v1/evaluations/jobs", json=payload, headers={"Idempotency-Key": "api-key"})
            second = client.post("/api/v1/evaluations/jobs", json=payload, headers={"Idempotency-Key": "api-key"})
            conflict = client.post("/api/v1/evaluations/jobs", json={**payload, "threshold": 0.5}, headers={"Idempotency-Key": "api-key"})
        assert first.status_code == 202
        assert second.status_code == 202 and second.json()["duplicate"] is True
        assert conflict.status_code == 409
    finally:
        database.close()


@pytest.mark.integration
def test_postgres_durable_claim_and_restart_persistence():
    url = os.getenv("LLMOPS_DATABASE_URL")
    if not url or not url.startswith("postgresql"):
        pytest.skip("Set LLMOPS_DATABASE_URL to an isolated PostgreSQL database.")
    database = Database(Settings(database_url=url))
    _cleanup_postgres_synthetic(database)
    manager = DurableJobManager(database, worker_id="integration-a", max_queue=20)
    job, _ = manager.submit_operation("synthetic", {"value": "persist"}, idempotency_key=f"restart-{uuid4()}", scope="integration")
    first = manager.claim_next("integration-a")
    assert first and first.job_id == job.job_id
    database.close()
    reopened = Database(Settings(database_url=url))
    reopened_manager = DurableJobManager(reopened, worker_id="integration-b", max_queue=20)
    assert reopened_manager.get(job.job_id).status == "running"
    with reopened.session() as session:
        row = session.get(__import__("app.persistence.models", fromlist=["JobRow"]).JobRow, job.job_id)
        row.lease_expires_at = reopened_manager._now() - timedelta(seconds=1)
    assert reopened_manager.recover_expired() == 1
    second = reopened_manager.claim_next("integration-b")
    assert second and second.job_id == job.job_id
    assert reopened_manager.complete(second, {"persisted": True})
    assert reopened_manager.get(job.job_id).status == "succeeded"
    reopened.close()


@pytest.mark.integration
def test_postgres_concurrent_workers_claim_distinct_jobs():
    url = os.getenv("LLMOPS_DATABASE_URL")
    if not url or not url.startswith("postgresql"):
        pytest.skip("Set LLMOPS_DATABASE_URL to an isolated PostgreSQL database.")
    database = Database(Settings(database_url=url))
    _cleanup_postgres_synthetic(database)
    manager = DurableJobManager(database, worker_id="seed", max_queue=20)
    ids = [manager.submit_operation("synthetic", {"value": i})[0].job_id for i in range(2)]
    first = manager.claim_next("worker-1")
    second = manager.claim_next("worker-2")
    assert {first.job_id, second.job_id} == set(ids)
    database.close()


@pytest.mark.integration
def test_postgres_independent_processes_share_idempotency_key():
    url = os.getenv("LLMOPS_DATABASE_URL")
    if not url or not url.startswith("postgresql"):
        pytest.skip("Set LLMOPS_DATABASE_URL to an isolated PostgreSQL database.")
    database = Database(Settings(database_url=url))
    _cleanup_postgres_synthetic(database)
    context = multiprocessing.get_context("spawn")
    barrier = context.Barrier(2)
    queue = context.Queue()
    key = f"process-race-{uuid4()}"
    processes = [context.Process(target=_duplicate_submit_process, args=(url, barrier, queue, key)) for _ in range(2)]
    for process in processes:
        process.start()
    results = [queue.get(timeout=30) for _ in processes]
    for process in processes:
        process.join(timeout=10)
    assert all(item[2] is None for item in results), results
    assert len({item[0] for item in results}) == 1, results
    assert sorted(item[1] for item in results) == [False, True]
    database.close()


@pytest.mark.integration
def test_independent_worker_process_executes_synthetic_job_and_recovers_termination():
    url = os.getenv("LLMOPS_DATABASE_URL")
    if not url or not url.startswith("postgresql"):
        pytest.skip("Set LLMOPS_DATABASE_URL to an isolated PostgreSQL database.")
    database = Database(Settings(database_url=url))
    _cleanup_postgres_synthetic(database)
    manager = DurableJobManager(database, worker_id="test-controller", max_queue=20)
    environment = os.environ.copy()
    environment["LLMOPS_DATABASE_URL"] = url
    environment["LLMOPS_JOB_BACKEND"] = "postgresql"
    environment["LLMOPS_JOB_LEASE_SECONDS"] = "2"
    environment["LLMOPS_JOB_HEARTBEAT_SECONDS"] = "0.5"
    job, _ = manager.submit_operation("synthetic", {"steps": 2, "delay_seconds": 0.01, "value": "worker"})
    completed = subprocess.run(
        [sys.executable, "-m", "app.worker", "--once", "--worker-id", "worker-process-a"],
        env=environment, cwd=os.getcwd(), timeout=45, capture_output=True, text=True,
    )
    assert completed.returncode == 0, completed.stderr
    assert manager.get(job.job_id).status == "succeeded"

    crashed_job, _ = manager.submit_operation("synthetic", {"steps": 1, "delay_seconds": 1.0, "value": "crash"})
    process = subprocess.Popen(
        [sys.executable, "-m", "app.worker", "--worker-id", "worker-process-crash"],
        env=environment, cwd=os.getcwd(), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    try:
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            if manager.get(crashed_job.job_id).status == "running":
                break
            time.sleep(0.2)
        assert manager.get(crashed_job.job_id).status == "running"
        process.terminate()
        process.wait(timeout=10)
        with database.session() as session:
            row = session.get(JobRow, crashed_job.job_id)
            row.lease_expires_at = manager._now() - timedelta(seconds=1)
        recovered = subprocess.run(
            [sys.executable, "-m", "app.worker", "--once", "--worker-id", "worker-process-recovery"],
            env=environment, cwd=os.getcwd(), timeout=45, capture_output=True, text=True,
        )
        assert recovered.returncode == 0, recovered.stderr
        assert manager.get(crashed_job.job_id).status == "succeeded"
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=10)
        database.close()
