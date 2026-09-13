from dataclasses import dataclass

from app.benchmark.models import BenchmarkResult
from app.benchmark.report import BenchmarkReport, ModelBenchmarkSummary


@dataclass(frozen=True)
class ModelComparison:
    model: str
    provider: str
    average_score: float
    pass_rate: float
    average_latency_ms: float | None
    average_tokens_per_second: float | None

    @property
    def efficiency_score(self) -> float | None:
        if (
            self.average_latency_ms is None
            or self.average_latency_ms <= 0
        ):
            return None

        return self.average_score / self.average_latency_ms


class BenchmarkComparator:

    @staticmethod
    def compare(
        summaries: list[ModelBenchmarkSummary],
    ) -> list[ModelComparison]:

        return [
            ModelComparison(
                model=summary.model,
                provider=summary.provider,
                average_score=summary.average_score,
                pass_rate=summary.pass_rate,
                average_latency_ms=summary.average_latency_ms,
                average_tokens_per_second=(
                    summary.average_tokens_per_second
                ),
            )
            for summary in summaries
        ]

    @staticmethod
    def compare_benchmark(
        benchmark: BenchmarkResult,
    ) -> list[ModelComparison]:

        report = BenchmarkReport(benchmark)

        return BenchmarkComparator.compare(
            report.summaries
        )

    @staticmethod
    def rank_by_score(
        comparisons: list[ModelComparison],
    ) -> list[ModelComparison]:

        return sorted(
            comparisons,
            key=lambda comparison: comparison.average_score,
            reverse=True,
        )

    @staticmethod
    def best_model(
        comparisons: list[ModelComparison],
    ) -> ModelComparison | None:

        if not comparisons:
            return None

        return max(
            comparisons,
            key=lambda comparison: comparison.average_score,
        )