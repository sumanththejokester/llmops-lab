from dataclasses import dataclass, field
from typing import Any

from app.evaluation.result import MetricResult


@dataclass
class EvaluationReport:

    results: list[MetricResult] = field(
        default_factory=list
    )

    aggregate_score: float = 0.0

    passed: bool = True

    metadata: dict[str, Any] = field(
        default_factory=dict
    )

    @property
    def scores(self) -> dict[str, float]:
        return {
            result.name: result.score
            for result in self.results
        }