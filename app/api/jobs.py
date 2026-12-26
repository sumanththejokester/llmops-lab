from __future__ import annotations

from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import Condition, Lock
from typing import Any, Callable
from uuid import uuid4
import hashlib
import json
from time import monotonic


@dataclass
class Job:
    job_id: str
    job_type: str
    status: str = "queued"
    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    started_at: datetime | None = None
    completed_at: datetime | None = None
    progress: float | None = None
    result: Any = None
    error: str | None = None
    run_id: str | None = None
    trace_id: str | None = None
    cancellation_requested: bool = False
    correlation_id: str | None = None
    tenant_id: str | None = None
    events: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "job_type": self.job_type,
            "status": self.status,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat()
            if self.started_at
            else None,
            "completed_at": self.completed_at.isoformat()
            if self.completed_at
            else None,
            "progress": self.progress,
            "result": self.result,
            "error": self.error,
            "run_id": self.run_id,
            "trace_id": self.trace_id,
            "cancellation_requested": self.cancellation_requested,
            "correlation_id": self.correlation_id,
            "tenant_id": self.tenant_id,
        }


class JobManager:
    """Bounded, process-local execution manager.

    Jobs are not durable and do not survive process restarts. A running
    synchronous function is not reported as cancelled unless it cooperates.
    """

    TERMINAL = {"succeeded", "failed", "cancelled"}

    def __init__(self, max_workers: int = 2, max_queue: int = 8):
        self.max_workers = max_workers
        self.max_queue = max_queue
        self._executor = ThreadPoolExecutor(max_workers=max_workers)
        self._jobs: dict[str, Job] = {}
        self._futures: dict[str, Future] = {}
        self._lock = Lock()
        self._condition = Condition(self._lock)

    def _transition(self, job: Job, status: str, **fields) -> None:
        if job.status in self.TERMINAL:
            return
        allowed = {
            "queued": {"running", "cancelled"},
            "running": {"succeeded", "failed", "cancelled"},
        }
        if status not in allowed.get(job.status, set()):
            raise RuntimeError(f"Invalid job transition: {job.status} -> {status}")
        job.status = status
        for key, value in fields.items():
            setattr(job, key, value)
        event_name = {
            "running": "started",
            "succeeded": "completed",
            "cancelled": "cancelled",
            "failed": "failed",
        }.get(status, status)
        self._emit(job, event_name)

    def _emit(self, job: Job, event_type: str, **data) -> None:
        event = {"event": event_type, "job_id": job.job_id, **data}
        # Retain a bounded replay window for polling/SSE subscribers.
        job.events.append(event)
        del job.events[:-100]
        self._condition.notify_all()

    def update_progress(self, job_id: str, progress: float | None, **data) -> None:
        with self._condition:
            job = self._get_unlocked(job_id)
            if job.status != "running":
                return
            if progress is not None and not 0 <= progress <= 1:
                raise ValueError("progress must be between 0 and 1")
            job.progress = progress
            self._emit(job, "progress", progress=progress, **data)

    def events_since(self, job_id: str, index: int = 0) -> tuple[list[dict], bool]:
        with self._lock:
            job = self._get_unlocked(job_id)
            events = job.events[index:]
            return list(events), job.status in self.TERMINAL

    def submit(
        self,
        job_type: str,
        function: Callable[..., Any],
        *args,
        correlation_id: str | None = None,
        tenant_id: str | None = None,
        **kwargs,
    ) -> Job:
        with self._lock:
            active = sum(
                job.status in {"queued", "running"}
                for job in self._jobs.values()
            )
            if active >= self.max_workers + self.max_queue:
                raise RuntimeError("Job queue capacity is exhausted.")

            job = Job(job_id=str(uuid4()), job_type=job_type, correlation_id=correlation_id, tenant_id=tenant_id)
            self._jobs[job.job_id] = job
            self._emit(job, "queued")

            future = self._executor.submit(
                self._execute,
                job.job_id,
                function,
                args,
                kwargs,
            )
            self._futures[job.job_id] = future
            return job

    def _execute(self, job_id, function, args, kwargs):
        with self._condition:
            job = self._jobs[job_id]
            if job.status == "cancelled":
                return
            self._transition(job, "running", started_at=datetime.now(timezone.utc))

        try:
            result = function(*args, **kwargs)
        except Exception as exc:
            with self._condition:
                job = self._jobs[job_id]
                if job.status not in self.TERMINAL:
                    self._transition(
                        job, "failed", error=f"{type(exc).__name__}: {exc}",
                        completed_at=datetime.now(timezone.utc),
                    )
            return

        with self._condition:
            job = self._jobs[job_id]
            if job.status not in self.TERMINAL:
                self._transition(
                    job, "succeeded", result=result,
                    completed_at=datetime.now(timezone.utc), progress=1.0,
                )

    def get(self, job_id: str) -> Job:
        with self._lock:
            return self._get_unlocked(job_id)

    def _get_unlocked(self, job_id: str) -> Job:
        if job_id not in self._jobs:
            raise KeyError(f"Job not found: {job_id}")
        return self._jobs[job_id]

    def list(self) -> list[Job]:
        with self._lock:
            return list(self._jobs.values())

    def cancel(self, job_id: str) -> Job:
        with self._lock:
            job = self._get_unlocked(job_id)
            if job.status in {"succeeded", "failed", "cancelled"}:
                return job
            job.cancellation_requested = True
            self._emit(job, "cancellation_requested")
            future = self._futures.get(job_id)
            if future is not None and future.cancel():
                self._transition(
                    job, "cancelled", completed_at=datetime.now(timezone.utc)
                )
            return job

    def shutdown(self):
        self._executor.shutdown(wait=False, cancel_futures=True)


class IdempotencyStore:
    """Bounded, process-local submission deduplication."""

    def __init__(self, max_entries: int = 1024, retention_seconds: float = 3600):
        self.max_entries = max_entries
        self.retention_seconds = retention_seconds
        self._entries: dict[str, tuple[str, str, float]] = {}
        self._lock = Lock()

    @staticmethod
    def fingerprint(payload: object) -> str:
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
        return hashlib.sha256(encoded.encode("utf-8")).hexdigest()

    def claim(self, key: str, fingerprint: str, job_id: str) -> tuple[str, str | None]:
        now = monotonic()
        with self._lock:
            self._entries = {
                k: value for k, value in self._entries.items()
                if now - value[2] < self.retention_seconds
            }
            existing = self._entries.get(key)
            if existing:
                if existing[0] != fingerprint:
                    return "conflict", None
                return "duplicate", existing[1]
            if len(self._entries) >= self.max_entries:
                oldest = min(self._entries, key=lambda item: self._entries[item][2])
                del self._entries[oldest]
            self._entries[key] = (fingerprint, job_id, now)
            return "created", job_id

    def check(self, key: str, fingerprint: str) -> tuple[str, str | None]:
        now = monotonic()
        with self._lock:
            entry = self._entries.get(key)
            if entry and now - entry[2] < self.retention_seconds:
                return ("conflict", None) if entry[0] != fingerprint else ("duplicate", entry[1])
            return "new", None

    def bind(self, key: str, fingerprint: str, job_id: str) -> None:
        with self._lock:
            self._entries[key] = (fingerprint, job_id, monotonic())

    def reserve(self, key: str, fingerprint: str, create: Callable[[], str]) -> tuple[str, str]:
        """Atomically deduplicate and create a submission under one lock."""
        with self._lock:
            existing = self._entries.get(key)
            if existing and monotonic() - existing[2] < self.retention_seconds:
                if existing[0] != fingerprint:
                    return "conflict", ""
                return "duplicate", existing[1]
            job_id = create()
            self._entries[key] = (fingerprint, job_id, monotonic())
            return "created", job_id
