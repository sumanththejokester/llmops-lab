from dataclasses import dataclass, field
from typing import Any

from app.regression.gates import QualityGateReport


@dataclass(frozen=True)
class RegressionCase:
    case_id: str
    input: str
    expected_output: str | None = None
    baseline_score: float | None = None
    metadata: dict[str, Any] = field(
        default_factory=dict
    )


@dataclass(frozen=True)
class RegressionConfig:
    minimum_score: float = 0.0
    maximum_allowed_drop: float = 0.0
    metric_thresholds: dict[str, float] = field(
        default_factory=dict
    )


@dataclass
class RegressionCaseResult:
    case_id: str
    score: float
    passed: bool
    baseline_score: float | None = None
    score_delta: float | None = None
    failure_reason: str | None = None
    metric_scores: dict[str, float] = field(
        default_factory=dict
    )
    quality_gates: QualityGateReport | None = None
    metadata: dict[str, Any] = field(
        default_factory=dict
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "score": self.score,
            "passed": self.passed,
            "baseline_score": self.baseline_score,
            "score_delta": self.score_delta,
            "failure_reason": self.failure_reason,
            "metric_scores": self.metric_scores,
            "quality_gates": (
                self.quality_gates.to_dict()
                if self.quality_gates is not None
                else None
            ),
            "metadata": self.metadata,
        }


@dataclass
class RegressionReport:
    results: list[RegressionCaseResult] = field(
        default_factory=list
    )
    passed: bool = True
    metadata: dict[str, Any] = field(
        default_factory=dict
    )

    @property
    def total_cases(self) -> int:
        return len(self.results)

    @property
    def passed_cases(self) -> int:
        return sum(
            result.passed
            for result in self.results
        )

    @property
    def failed_cases(self) -> int:
        return sum(
            not result.passed
            for result in self.results
        )

    @property
    def pass_rate(self) -> float:
        if not self.results:
            return 0.0

        return (
            self.passed_cases /
            self.total_cases
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "total_cases": self.total_cases,
            "passed_cases": self.passed_cases,
            "failed_cases": self.failed_cases,
            "pass_rate": self.pass_rate,
            "results": [
                result.to_dict()
                for result in self.results
            ],
            "metadata": self.metadata,
        }