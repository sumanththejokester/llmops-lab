from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any

from app.models.result import GenerationResult


@dataclass
class RunRecord:
    run_id: str
    trace_id: str

    started_at: datetime

    prompt: str
    result: GenerationResult | None = None

    status: str = "success"
    error: str | None = None

    metadata: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)

        data["started_at"] = self.started_at.isoformat()

        if self.result is not None:
            data["result"]["timestamp"] = (
                self.result.timestamp.isoformat()
                if self.result.timestamp
                else None
            )

        return data