from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class RAGBenchmarkModel:
    """
    Configuration describing one model to benchmark.
    """

    provider: str
    model: str
    name: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.provider.strip():
            raise ValueError(
                "provider cannot be empty."
            )

        if not self.model.strip():
            raise ValueError(
                "model cannot be empty."
            )

        if self.name is not None and not self.name.strip():
            raise ValueError(
                "name cannot be blank when provided."
            )

        if not isinstance(self.metadata, dict):
            raise TypeError(
                "metadata must be a dictionary."
            )

    @property
    def display_name(self) -> str:
        return self.name or self.model

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "model": self.model,
            "name": self.name,
            "display_name": self.display_name,
            "metadata": dict(self.metadata),
        }


@dataclass
class RAGBenchmarkModelResult:
    """
    Benchmark result for one model.
    """

    provider: str
    model: str

    retrieval_metrics: dict[str, float] = field(
        default_factory=dict
    )

    generation_metrics: dict[str, float] = field(
        default_factory=dict
    )

    operational_metrics: dict[str, float] = field(
        default_factory=dict
    )

    evaluated_cases: int = 0
    failed_cases: int = 0

    failures: list[dict[str, Any]] = field(
        default_factory=list
    )

    metadata: dict[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:
        if not self.provider.strip():
            raise ValueError(
                "provider cannot be empty."
            )

        if not self.model.strip():
            raise ValueError(
                "model cannot be empty."
            )

        if self.evaluated_cases < 0:
            raise ValueError(
                "evaluated_cases cannot be negative."
            )

        if self.failed_cases < 0:
            raise ValueError(
                "failed_cases cannot be negative."
            )

        for name, metrics in {
            "retrieval_metrics": self.retrieval_metrics,
            "generation_metrics": self.generation_metrics,
            "operational_metrics": self.operational_metrics,
        }.items():
            if not isinstance(metrics, dict):
                raise TypeError(
                    f"{name} must be a dictionary."
                )

            for metric_name, value in metrics.items():
                if not isinstance(value, (int, float)):
                    raise TypeError(
                        f"{name}[{metric_name}] must be numeric."
                    )

        if not isinstance(self.failures, list):
            raise TypeError(
                "failures must be a list."
            )

        if not isinstance(self.metadata, dict):
            raise TypeError(
                "metadata must be a dictionary."
            )

    @property
    def total_cases(self) -> int:
        return self.evaluated_cases + self.failed_cases

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "model": self.model,
            "retrieval_metrics": dict(
                self.retrieval_metrics
            ),
            "generation_metrics": dict(
                self.generation_metrics
            ),
            "operational_metrics": dict(
                self.operational_metrics
            ),
            "evaluated_cases": self.evaluated_cases,
            "failed_cases": self.failed_cases,
            "total_cases": self.total_cases,
            "failures": list(self.failures),
            "metadata": dict(self.metadata),
        }


@dataclass
class RAGBenchmarkSummary:
    """
    Aggregate benchmark information across models.
    """

    total_models: int
    total_cases: int
    model_results: list[RAGBenchmarkModelResult] = field(
        default_factory=list
    )

    def __post_init__(self) -> None:
        if self.total_models < 0:
            raise ValueError(
                "total_models cannot be negative."
            )

        if self.total_cases < 0:
            raise ValueError(
                "total_cases cannot be negative."
            )

        if not isinstance(self.model_results, list):
            raise TypeError(
                "model_results must be a list."
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_models": self.total_models,
            "total_cases": self.total_cases,
            "model_results": [
                result.to_dict()
                for result in self.model_results
            ],
        }


@dataclass
class RAGBenchmarkRun:
    """
    Complete benchmark execution across multiple models.
    """

    benchmark_id: str
    dataset_id: str

    results: list[RAGBenchmarkModelResult] = field(
        default_factory=list
    )

    metadata: dict[str, Any] = field(
        default_factory=dict
    )

    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    def __post_init__(self) -> None:
        if not self.benchmark_id.strip():
            raise ValueError(
                "benchmark_id cannot be empty."
            )

        if not self.dataset_id.strip():
            raise ValueError(
                "dataset_id cannot be empty."
            )

        if not isinstance(self.results, list):
            raise TypeError(
                "results must be a list."
            )

        if not isinstance(self.metadata, dict):
            raise TypeError(
                "metadata must be a dictionary."
            )

    @property
    def total_models(self) -> int:
        return len(self.results)

    def add_result(
        self,
        result: RAGBenchmarkModelResult,
    ) -> None:
        if not isinstance(
            result,
            RAGBenchmarkModelResult,
        ):
            raise TypeError(
                "result must be a RAGBenchmarkModelResult."
            )

        self.results.append(result)

    def summary(self) -> RAGBenchmarkSummary:
        total_cases = 0

        if self.results:
            total_cases = max(
                result.total_cases
                for result in self.results
            )

        return RAGBenchmarkSummary(
            total_models=self.total_models,
            total_cases=total_cases,
            model_results=list(self.results),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "benchmark_id": self.benchmark_id,
            "dataset_id": self.dataset_id,
            "results": [
                result.to_dict()
                for result in self.results
            ],
            "metadata": dict(self.metadata),
            "created_at": self.created_at.isoformat(),
        }