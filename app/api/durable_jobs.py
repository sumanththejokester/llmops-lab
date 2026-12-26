from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import json
import random
from typing import Any
from uuid import uuid4

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError

from app.api.jobs import Job
from app.core.config import settings
from app.persistence.database import Database
from app.persistence.models import JobAttemptRow, JobEventRow, JobIdempotencyRow, JobRow, WorkerRow


class DurableJobError(RuntimeError):
    pass


class DurableIdempotencyConflict(DurableJobError):
    pass


class DurableJobUnavailable(DurableJobError):
    pass


TERMINAL = {"succeeded", "failed", "cancelled", "recovery_required"}
ACTIVE = {"queued", "running", "retry_waiting"}
RETRYABLE = {"provider_timeout", "provider_connection", "rate_limit", "redis_unavailable", "worker_crash", "database_unavailable"}
SUPPORTED_OPERATION_TYPES = {"evaluation", "benchmark", "rag_benchmark", "rag_evaluation", "judge_calibration", "experiment", "regression", "redteam", "adaptive_redteam", "agent", "synthetic"}


@dataclass(frozen=True)
class ClaimedJob:
    job_id: str
    operation_type: str
    payload: dict[str, Any]
    worker_id: str
    ownership_token: str
    ownership_generation: int
    attempt_number: int


def canonical_fingerprint(payload: object) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


class DurableJobManager:
    """PostgreSQL-backed job repository and state machine.

    Every mutation is short-lived and owner-checked. Inference is never run
    while a database transaction is open; workers claim, commit, execute and
    then conditionally publish a result.
    """

    def __init__(self, database: Database, *, worker_id: str = "api", max_queue: int | None = None):
        self.database = database
        self.worker_id = worker_id
        self.max_queue = max_queue or settings.job_max_queue
        self.lease_seconds = settings.job_lease_seconds
        self.event_retention = settings.job_event_retention

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)

    def _view(self, row: JobRow) -> Job:
        return Job(
            job_id=row.job_id,
            job_type=row.operation_type,
            status=row.status,
            created_at=row.created_at,
            started_at=row.started_at,
            completed_at=row.completed_at,
            progress=row.progress,
            result=row.result,
            error=(f"{row.error_classification}: {row.error_message}" if row.error_classification else row.error_message),
            correlation_id=row.correlation_id,
            cancellation_requested=row.cancellation_requested_at is not None,
            tenant_id=(row.payload or {}).get("tenant_id"),
        )

    def _emit(self, session, job_id: str, event_type: str, **payload) -> None:
        session.add(JobEventRow(job_id=job_id, event_type=event_type, payload=payload, created_at=self._now()))
        # Retention is bounded by deleting only older rows for this job. This
        # is intentionally not part of the claim transaction.
        old = session.execute(
            select(JobEventRow.event_id).where(JobEventRow.job_id == job_id).order_by(JobEventRow.event_id.desc()).offset(self.event_retention)
        ).scalars().all()
        if old:
            session.query(JobEventRow).filter(JobEventRow.event_id.in_(old)).delete(synchronize_session=False)

    def submit_operation(
        self,
        operation_type: str,
        payload: dict[str, Any],
        *,
        correlation_id: str | None = None,
        idempotency_key: str | None = None,
        scope: str = "default",
        priority: int = 0,
        max_attempts: int | None = None,
    ) -> tuple[Job, bool]:
        if operation_type not in SUPPORTED_OPERATION_TYPES:
            raise DurableJobError(f"Unsupported durable operation: {operation_type}")
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
        if len(encoded.encode("utf-8")) > settings.job_payload_max_bytes:
            raise DurableJobError("Job payload exceeds the configured size limit.")
        now = self._now()
        fingerprint = canonical_fingerprint(payload)
        try:
            with self.database.session() as session:
                if idempotency_key:
                    existing = session.get(JobIdempotencyRow, {"scope": scope, "idempotency_key": idempotency_key})
                    expires_at = existing.expires_at if existing else None
                    if expires_at is not None and expires_at.tzinfo is None:
                        expires_at = expires_at.replace(tzinfo=timezone.utc)
                    if existing and (expires_at is None or expires_at > now):
                        if existing.fingerprint != fingerprint:
                            raise DurableIdempotencyConflict("Idempotency-Key was used with a different request.")
                        row = session.get(JobRow, existing.job_id)
                        if row is None:
                            raise DurableJobError("Durable idempotency record references a missing job.")
                        return self._view(row), True
                count = session.execute(select(func.count(JobRow.job_id)).where(JobRow.status.in_(ACTIVE))).scalar_one()
                if count >= self.max_queue:
                    raise DurableJobError("Job queue capacity is exhausted.")
                job_id = str(uuid4())
                row = JobRow(
                    job_id=job_id, operation_type=operation_type, payload_schema_version=1,
                    payload=payload, status="queued", priority=priority, created_at=now,
                    available_at=now, attempt_count=0, max_attempts=max_attempts or settings.job_max_attempts,
                    ownership_generation=0, progress_metadata={}, correlation_id=correlation_id,
                )
                session.add(row)
                session.flush()
                if idempotency_key:
                    session.add(JobIdempotencyRow(
                        scope=scope, idempotency_key=idempotency_key, fingerprint=fingerprint,
                        job_id=job_id, created_at=now,
                        expires_at=now + timedelta(seconds=3600),
                    ))
                    session.flush()
                self._emit(session, job_id, "submitted", operation_type=operation_type)
                return self._view(row), False
        except IntegrityError as exc:
            if idempotency_key:
                # A concurrent submitter may have won the unique scoped key
                # race. Re-read after rollback and return its durable job.
                with self.database.session() as session:
                    existing = session.get(JobIdempotencyRow, {"scope": scope, "idempotency_key": idempotency_key})
                    if existing and existing.fingerprint == fingerprint:
                        row = session.get(JobRow, existing.job_id)
                        if row is not None:
                            return self._view(row), True
            raise DurableJobUnavailable("Concurrent durable job submission could not be committed.") from exc

    def get(self, job_id: str) -> Job:
        with self.database.session() as session:
            row = session.get(JobRow, job_id)
            if row is None:
                raise KeyError(f"Job not found: {job_id}")
            return self._view(row)

    def list(self) -> list[Job]:
        with self.database.session() as session:
            rows = session.execute(select(JobRow).order_by(JobRow.created_at.desc()).limit(1000)).scalars().all()
            return [self._view(row) for row in rows]

    def cancel(self, job_id: str) -> Job:
        now = self._now()
        with self.database.session() as session:
            row = session.get(JobRow, job_id, with_for_update=True)
            if row is None:
                raise KeyError(f"Job not found: {job_id}")
            if row.status not in TERMINAL:
                row.cancellation_requested_at = now
                self._emit(session, job_id, "cancellation_requested")
                if row.status in {"queued", "retry_waiting"}:
                    row.status = "cancelled"
                    row.completed_at = now
                    self._emit(session, job_id, "cancelled", reason="queued_cancellation")
            return self._view(row)

    def events_since(self, job_id: str, last_event_id: int = 0) -> tuple[list[dict[str, Any]], bool]:
        with self.database.session() as session:
            row = session.get(JobRow, job_id)
            if row is None:
                raise KeyError(f"Job not found: {job_id}")
            events = session.execute(
                select(JobEventRow).where(JobEventRow.job_id == job_id, JobEventRow.event_id > last_event_id).order_by(JobEventRow.event_id).limit(self.event_retention)
            ).scalars().all()
            return [dict(event_id=e.event_id, event=e.event_type, job_id=e.job_id, **(e.payload or {})) for e in events], row.status in TERMINAL

    def claim_next(self, worker_id: str) -> ClaimedJob | None:
        now = self._now()
        with self.database.session() as session:
            row = session.execute(
                select(JobRow).where(
                    JobRow.status.in_(["queued", "retry_waiting"]),
                    JobRow.available_at <= now,
                    JobRow.cancellation_requested_at.is_(None),
                    JobRow.attempt_count < JobRow.max_attempts,
                ).order_by(JobRow.priority.desc(), JobRow.created_at).with_for_update(skip_locked=True).limit(1)
            ).scalar_one_or_none()
            if row is None:
                return None
            token = uuid4().hex
            row.status = "running"
            row.worker_id = worker_id
            row.ownership_token = token
            row.ownership_generation += 1
            row.attempt_count += 1
            row.started_at = now
            row.lease_expires_at = now + timedelta(seconds=self.lease_seconds)
            attempt = JobAttemptRow(
                job_id=row.job_id, attempt_number=row.attempt_count, worker_id=worker_id,
                ownership_token=token, ownership_generation=row.ownership_generation,
                started_at=now, status="running", metadata_json={},
            )
            session.add(attempt)
            self._emit(session, row.job_id, "claimed", worker_id=worker_id, attempt=row.attempt_count)
            self._emit(session, row.job_id, "started", worker_id=worker_id)
            return ClaimedJob(row.job_id, row.operation_type, row.payload, worker_id, token, row.ownership_generation, row.attempt_count)

    def heartbeat(self, worker_id: str) -> None:
        now = self._now()
        with self.database.session() as session:
            row = session.get(WorkerRow, worker_id)
            if row is None:
                session.add(WorkerRow(worker_id=worker_id, started_at=now, heartbeat_at=now, status="running", metadata_json={}))
            else:
                row.heartbeat_at = now
                row.status = "running"

    def stop_worker(self, worker_id: str) -> None:
        with self.database.session() as session:
            row = session.get(WorkerRow, worker_id)
            if row:
                row.status = "stopped"
                row.heartbeat_at = self._now()

    def renew(self, claim: ClaimedJob) -> bool:
        now = self._now()
        with self.database.session() as session:
            result = session.execute(update(JobRow).where(
                JobRow.job_id == claim.job_id, JobRow.status == "running", JobRow.worker_id == claim.worker_id,
                JobRow.ownership_token == claim.ownership_token, JobRow.ownership_generation == claim.ownership_generation,
            ).values(lease_expires_at=now + timedelta(seconds=self.lease_seconds)))
            return result.rowcount == 1

    def update_progress(self, claim: ClaimedJob, progress: float | None, **metadata) -> bool:
        if progress is not None and not 0 <= progress <= 1:
            raise ValueError("progress must be between 0 and 1")
        with self.database.session() as session:
            row = session.execute(select(JobRow).where(
                JobRow.job_id == claim.job_id, JobRow.status == "running", JobRow.worker_id == claim.worker_id,
                JobRow.ownership_token == claim.ownership_token, JobRow.ownership_generation == claim.ownership_generation,
            ).with_for_update()).scalar_one_or_none()
            if row is None:
                return False
            row.progress = progress
            row.progress_metadata = metadata
            self._emit(session, claim.job_id, "progress", progress=progress, **metadata)
            return True

    def is_cancelled(self, claim: ClaimedJob) -> bool:
        with self.database.session() as session:
            row = session.get(JobRow, claim.job_id)
            return row is None or row.cancellation_requested_at is not None or row.status == "cancelled"

    def complete(self, claim: ClaimedJob, result: dict[str, Any]) -> bool:
        now = self._now()
        with self.database.session() as session:
            row = session.execute(select(JobRow).where(
                JobRow.job_id == claim.job_id, JobRow.status == "running", JobRow.worker_id == claim.worker_id,
                JobRow.ownership_token == claim.ownership_token, JobRow.ownership_generation == claim.ownership_generation,
            ).with_for_update()).scalar_one_or_none()
            if row is None:
                return False
            if row.cancellation_requested_at is not None:
                row.status = "cancelled"
                row.completed_at = now
                self._emit(session, claim.job_id, "cancelled", reason="cooperative")
            else:
                row.status = "succeeded"
                row.result = result
                row.progress = 1.0
                row.completed_at = now
                self._emit(session, claim.job_id, "completed")
            session.execute(update(JobAttemptRow).where(JobAttemptRow.job_id == claim.job_id, JobAttemptRow.attempt_number == claim.attempt_number).values(ended_at=now, status=row.status))
            return True

    def fail(self, claim: ClaimedJob, classification: str, message: str, *, retry: bool | None = None) -> bool:
        now = self._now()
        should_retry = classification in RETRYABLE if retry is None else retry
        with self.database.session() as session:
            row = session.execute(select(JobRow).where(
                JobRow.job_id == claim.job_id, JobRow.status == "running", JobRow.worker_id == claim.worker_id,
                JobRow.ownership_token == claim.ownership_token, JobRow.ownership_generation == claim.ownership_generation,
            ).with_for_update()).scalar_one_or_none()
            if row is None:
                return False
            if row.cancellation_requested_at is not None:
                row.status = "cancelled"
                row.completed_at = now
            elif should_retry and row.attempt_count < row.max_attempts:
                delay = min(settings.job_retry_max_seconds, settings.job_retry_base_seconds * (2 ** max(row.attempt_count - 1, 0)))
                delay *= 0.8 + random.random() * 0.4
                row.status = "retry_waiting"
                row.available_at = now + timedelta(seconds=delay)
                row.error_classification = classification
                row.error_message = message
                self._emit(session, claim.job_id, "retry_scheduled", delay_seconds=delay, classification=classification)
            else:
                row.status = "failed"
                row.completed_at = now
                row.error_classification = classification
                row.error_message = message
                self._emit(session, claim.job_id, "failed", classification=classification)
            session.execute(update(JobAttemptRow).where(JobAttemptRow.job_id == claim.job_id, JobAttemptRow.attempt_number == claim.attempt_number).values(ended_at=now, status=row.status, error_classification=classification, error_message=message))
            return True

    def recover_expired(self) -> int:
        now = self._now()
        recovered = 0
        with self.database.session() as session:
            rows = session.execute(select(JobRow).where(JobRow.status == "running", JobRow.lease_expires_at < now).with_for_update(skip_locked=True)).scalars().all()
            for row in rows:
                row.worker_id = None
                row.ownership_token = None
                row.lease_expires_at = None
                row.error_classification = "worker_crash"
                row.error_message = "Ownership lease expired before terminal persistence."
                if row.cancellation_requested_at is not None:
                    row.status = "cancelled"
                    row.completed_at = now
                    self._emit(session, row.job_id, "cancelled", reason="lease_expired")
                elif row.attempt_count < row.max_attempts:
                    row.status = "retry_waiting"
                    row.available_at = now
                    self._emit(session, row.job_id, "ownership_expired", recovery="retry")
                else:
                    row.status = "recovery_required"
                    row.completed_at = now
                    self._emit(session, row.job_id, "ownership_expired", recovery="manual_review")
                recovered += 1
        return recovered

    def shutdown(self):
        return None
