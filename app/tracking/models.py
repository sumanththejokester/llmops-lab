from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class ExperimentRecord:
    experiment_id: str
    name: str

    experiment_type: str

    started_at: datetime = field(
        default_factory=lambda: datetime.now(
            timezone.utc
        )
    )

    ended_at: datetime | None = None

    model: str | None = None
    provider: str | None = None

    dataset_id: str | None = None
    dataset_version: str | None = None

    parameters: dict[str, Any] = field(
        default_factory=dict
    )

    metrics: dict[str, float] = field(
        default_factory=dict
    )

    artifacts: list[str] = field(
        default_factory=list
    )

    metadata: dict[str, Any] = field(
        default_factory=dict
    )

    status: str = "running"

    def finish(
        self,
        status: str = "success",
    ) -> None:

        self.status = status
        self.ended_at = datetime.now(
            timezone.utc
        )