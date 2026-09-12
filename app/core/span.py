from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
import uuid


@dataclass
class Span:
    name: str

    span_id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )

    started_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    status: str = "running"

    metadata: dict[str, Any] = field(
        default_factory=dict
    )

    ended_at: datetime | None = None

    def finish(
        self,
        status: str = "success",
    ) -> None:
        self.status = status
        self.ended_at = datetime.now(timezone.utc)

    @property
    def duration_ms(self) -> float | None:
        if self.ended_at is None:
            return None

        return (
            self.ended_at - self.started_at
        ).total_seconds() * 1000

    def to_dict(self) -> dict[str, Any]:
        return {
            "span_id": self.span_id,
            "name": self.name,
            "status": self.status,
            "started_at": self.started_at.isoformat(),
            "ended_at": (
                self.ended_at.isoformat()
                if self.ended_at
                else None
            ),
            "duration_ms": self.duration_ms,
            "metadata": self.metadata,
        }