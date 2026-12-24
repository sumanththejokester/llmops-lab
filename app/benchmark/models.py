from dataclasses import dataclass, field
from typing import Any
from collections import defaultdict


@dataclass(frozen=True)
class BenchmarkModel:
    model: str
    provider: str = "ollama"

    generation_kwargs: dict[str, Any] = field(
        default_factory=dict
    )


@dataclass
class BenchmarkCaseResult:
    case_id: str

    model: str
    provider: str

    output: str

    evaluation_score: float
    passed: bool

    latency_ms: float | None = None

    prompt_tokens: int | None = None
    completion_tokens: int | None = None

    tokens_per_second: float | None = None

    evaluation_id: str | None = None
    run_id: str | None = None
    trace_id: str | None = None

    metadata: dict[str, Any] = field(
        default_factory=dict
    )
    status: str = "completed"
    error: str | None = None


@dataclass
class BenchmarkResult:
    benchmark_id: str

    results: list[BenchmarkCaseResult] = field(
        default_factory=list
    )

    metadata: dict[str, Any] = field(
        default_factory=dict
    )

    @property
    def total_cases(self) -> int:
        return len(self.results)
    
    @property
    def model_summary(self) -> dict[str, dict[str, float]]:
        grouped: dict[str, list[BenchmarkCaseResult]] = defaultdict(list)

        for result in self.results:
            grouped[result.model].append(result)

        summary: dict[str, dict[str, float]] = {}

        for model, results in grouped.items():
            total = len(results)

            scores = [
                result.evaluation_score
                for result in results
            ]

            latencies = [
                result.latency_ms
                for result in results
                if result.latency_ms is not None
            ]

            throughput = [
                result.tokens_per_second
                for result in results
                if result.tokens_per_second is not None
            ]

            summary[model] = {
                "case_count": float(total),
                "average_score": (
                    sum(scores) / len(scores)
                    if scores
                    else 0.0
                ),
                "pass_rate": (
                    sum(
                        1
                        for result in results
                        if result.passed
                    )
                    / total
                    if total
                    else 0.0
                ),
                "average_latency_ms": (
                    sum(latencies) / len(latencies)
                    if latencies
                    else 0.0
                ),
                "average_tokens_per_second": (
                    sum(throughput) / len(throughput)
                    if throughput
                    else 0.0
                ),
            }

        return summary
