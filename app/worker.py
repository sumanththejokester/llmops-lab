from __future__ import annotations

import argparse
import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

from app.api.dependencies import ApplicationContainer
from app.api.durable_jobs import DurableJobManager, ClaimedJob
from app.api.operation_registry import execute_operation
from app.core.coordination import CoordinationUnavailable
from app.core.config import settings
from app.models.errors import ProviderError
from app.persistence.database import Database

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s worker=%(name)s %(message)s")


class DurableWorker:
    def __init__(self, worker_id: str | None = None, *, once: bool = False, concurrency: int | None = None):
        if settings.job_backend != "postgresql":
            raise RuntimeError("Durable workers require LLMOPS_JOB_BACKEND=postgresql.")
        self.worker_id = worker_id or f"worker-{uuid4().hex[:12]}"
        self.once = once
        self.concurrency = max(1, concurrency or settings.job_worker_concurrency)
        self.database = Database(settings)
        self.manager = DurableJobManager(self.database, worker_id=self.worker_id)
        self.container = ApplicationContainer()
        self.stop_event = threading.Event()
        self.logger = logging.getLogger(self.worker_id)

    def _heartbeat(self):
        while not self.stop_event.wait(settings.job_heartbeat_seconds):
            try:
                self.manager.heartbeat(self.worker_id)
            except Exception:
                self.logger.exception("worker heartbeat failed")

    def _execute(self, claim: ClaimedJob):
        self.logger.info("claimed job=%s operation=%s attempt=%s", claim.job_id, claim.operation_type, claim.attempt_number)
        renew_stop = threading.Event()

        def renew():
            interval = max(0.5, min(settings.job_heartbeat_seconds, settings.job_lease_seconds / 3))
            while not renew_stop.wait(interval):
                if not self.manager.renew(claim):
                    return

        renew_thread = threading.Thread(target=renew, name=f"lease-{claim.job_id}", daemon=True)
        renew_thread.start()
        try:
            self.container.initialize()
            checkpoint_repository = None
            if self.container.database is not None:
                from app.persistence.execution_repositories import SqlCaseCheckpointRepository
                checkpoint_repository = SqlCaseCheckpointRepository(self.container.database)
            result = execute_operation(
                claim.operation_type,
                claim.payload,
                self.container,
                progress=lambda value, **meta: self.manager.update_progress(claim, value, **meta),
                cancelled=lambda: self.manager.is_cancelled(claim),
                checkpoint_repository=checkpoint_repository,
                checkpoint_job_id=claim.job_id,
                checkpoint_attempt_number=claim.attempt_number,
                claim=claim,
            )
            if self.manager.is_cancelled(claim) and not result.get("cancelled"):
                result = {**result, "cancelled": True, "partial": True}
            if claim.operation_type == "agent" and self.container.database is not None:
                from app.persistence.execution_repositories import SqlAgentTrajectoryRepository
                SqlAgentTrajectoryRepository(self.container.database).save(result, job_id=claim.job_id, claim=claim)
            if self.container.database is not None and claim.operation_type not in {"synthetic", "agent"}:
                from app.persistence.operation_results import SqlOperationResultRepository
                SqlOperationResultRepository(self.container.database).save(
                    claim.operation_type, result, job_id=claim.job_id,
                    attempt_number=claim.attempt_number, claim=claim,
                    request=claim.payload,
                )
            if not self.manager.complete(claim, result):
                self.logger.warning("job=%s completion fenced by newer ownership", claim.job_id)
        except PermissionError as exc:
            self.manager.fail(claim, "policy_failure", str(exc), retry=False)
        except ValueError as exc:
            self.manager.fail(claim, "invalid_request", str(exc), retry=False)
        except TimeoutError as exc:
            self.manager.fail(claim, "provider_timeout", str(exc), retry=True)
        except CoordinationUnavailable as exc:
            self.manager.fail(claim, "redis_unavailable", str(exc), retry=True)
        except ProviderError as exc:
            classification = "provider_connection" if getattr(exc, "retryable", False) else "provider_failure"
            self.manager.fail(claim, classification, str(exc), retry=classification == "provider_connection")
        except Exception as exc:
            self.logger.exception("job=%s execution failed", claim.job_id)
            self.manager.fail(claim, "application_failure", f"{type(exc).__name__}: {exc}", retry=False)
        finally:
            renew_stop.set()
            renew_thread.join(timeout=1)

    def run(self):
        self.manager.heartbeat(self.worker_id)
        heartbeat = threading.Thread(target=self._heartbeat, name="worker-heartbeat", daemon=True)
        heartbeat.start()
        executor = ThreadPoolExecutor(max_workers=self.concurrency, thread_name_prefix="durable-job")
        futures = set()
        try:
            while not self.stop_event.is_set():
                self.manager.recover_expired()
                futures = {future for future in futures if not future.done()}
                while len(futures) < self.concurrency:
                    claim = self.manager.claim_next(self.worker_id)
                    if claim is None:
                        break
                    futures.add(executor.submit(self._execute, claim))
                    if self.once:
                        break
                if self.once:
                    for future in futures:
                        future.result()
                    return
                if not futures:
                    self.stop_event.wait(settings.job_poll_interval_seconds)
                else:
                    self.stop_event.wait(min(settings.job_poll_interval_seconds, 0.1))
        finally:
            self.stop_event.set()
            heartbeat.join(timeout=1)
            executor.shutdown(wait=True, cancel_futures=False)
            self.manager.stop_worker(self.worker_id)
            self.container.close()
            self.database.close()


def main():
    parser = argparse.ArgumentParser(description="LLMOps Lab durable PostgreSQL job worker")
    parser.add_argument("--worker-id")
    parser.add_argument("--once", action="store_true", help="claim at most one job and exit")
    parser.add_argument("--concurrency", type=int, help="maximum simultaneous jobs for this worker")
    args = parser.parse_args()
    DurableWorker(args.worker_id, once=args.once, concurrency=args.concurrency).run()


if __name__ == "__main__":
    main()
