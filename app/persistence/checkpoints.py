from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from app.persistence.execution_repositories import SqlCaseCheckpointRepository


@dataclass(frozen=True)
class CaseCheckpointContext:
    """Small runner-facing adapter for compatible per-case recovery."""

    repository: SqlCaseCheckpointRepository | Any
    job_id: str
    operation_type: str
    attempt_number: int = 1
    payload_schema_version: int = 1
    cancelled: Callable[[], bool] | None = None

    def identity(self, **values: Any) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "operation_type": self.operation_type,
            "payload_schema_version": self.payload_schema_version,
            **values,
        }

    def load(self, case_id: str, identity: dict[str, Any]) -> Any | None:
        return self.repository.get_compatible(self.job_id, self.operation_type, case_id, identity)

    def save(self, case_id: str, identity: dict[str, Any], result: dict[str, Any]) -> None:
        self.repository.put(self.job_id, self.operation_type, case_id, identity, result, self.attempt_number)

    def is_cancelled(self) -> bool:
        return bool(self.cancelled and self.cancelled())
