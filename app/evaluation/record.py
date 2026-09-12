from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from app.evaluation.report import EvaluationReport


@dataclass
class EvaluationRecord:
    evaluation_id: str
    run_id: str
    trace_id: str

    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    dataset_id: str | None = None
    dataset_version: str | None = None

    model: str | None = None
    provider: str | None = None

    report: EvaluationReport | None = None

    metadata: dict[str, Any] = field(
        default_factory=dict
    )

    def to_dict(self) -> dict[str, Any]:

        return {
            "evaluation_id": self.evaluation_id,
            "run_id": self.run_id,
            "trace_id": self.trace_id,
            "created_at": self.created_at.isoformat(),
            "dataset_id": self.dataset_id,
            "dataset_version": self.dataset_version,
            "model": self.model,
            "provider": self.provider,
            "report": self._report_to_dict(),
            "metadata": self.metadata,
        }

    def _report_to_dict(self) -> dict[str, Any] | None:

        if self.report is None:
            return None

        return {
            "aggregate_score": self.report.aggregate_score,
            "passed": self.report.passed,
            "results": [
                {
                    "name": result.name,
                    "score": result.score,
                    "metadata": result.metadata,
                }
                for result in self.report.results
            ],
            "metadata": self.report.metadata,
        }