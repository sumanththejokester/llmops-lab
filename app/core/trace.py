from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
import uuid

from app.core.event import Event
from app.core.span import Span


@dataclass
class Trace:
    trace_id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )

    started_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    name: str = "llm_generation"

    status: str = "running"

    metadata: dict[str, Any] = field(
        default_factory=dict
    )

    spans: list[Span] = field(
        default_factory=list
    )

    events: list[Event] = field(
        default_factory=list
    )

    ended_at: datetime | None = None

    def start_span(
        self,
        name: str,
        metadata: dict[str, Any] | None = None,
    ) -> Span:

        span = Span(
            name=name,
            metadata=metadata or {},
        )

        self.spans.append(span)

        return span

    def add_event(
        self,
        name: str,
        metadata: dict[str, Any] | None = None,
    ) -> Event:

        event = Event(
            name=name,
            metadata=metadata or {},
        )

        self.events.append(event)

        return event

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
            "trace_id": self.trace_id,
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
            "spans": [
                span.to_dict()
                for span in self.spans
            ],
            "events": [
                event.to_dict()
                for event in self.events
            ],
        }