from dataclasses import dataclass

from app.benchmark.models import (
    BenchmarkCaseResult,
    BenchmarkResult,
)


@dataclass(frozen=True)
class ModelBenchmarkSummary:
    model: str
    provider: str

    total_cases: int

    average_score: float
    pass_rate: float

    average_latency_ms: float | None

    average_prompt_tokens: float | None
    average_completion_tokens: float | None

    average_tokens_per_second: float | None


class BenchmarkReport:

    def __init__(
        self,
        benchmark: BenchmarkResult,
    ):
        self.benchmark = benchmark

    @property
    def summaries(
        self,
    ) -> list[ModelBenchmarkSummary]:

        groups: dict[
            tuple[str, str],
            list[BenchmarkCaseResult],
        ] = {}

        for result in self.benchmark.results:

            key = (
                result.model,
                result.provider,
            )

            groups.setdefault(
                key,
                [],
            ).append(result)

        return [
            self._build_summary(
                model=model,
                provider=provider,
                results=results,
            )
            for (
                model,
                provider
            ), results in groups.items()
        ]

    def _build_summary(
        self,
        model: str,
        provider: str,
        results: list[BenchmarkCaseResult],
    ) -> ModelBenchmarkSummary:

        total_cases = len(results)

        average_score = (
            sum(
                result.evaluation_score
                for result in results
            )
            / total_cases
        )

        pass_rate = (
            sum(
                result.passed
                for result in results
            )
            / total_cases
        )

        return ModelBenchmarkSummary(
            model=model,
            provider=provider,
            total_cases=total_cases,
            average_score=average_score,
            pass_rate=pass_rate,
            average_latency_ms=(
                self._average(
                    result.latency_ms
                    for result in results
                )
            ),
            average_prompt_tokens=(
                self._average(
                    result.prompt_tokens
                    for result in results
                )
            ),
            average_completion_tokens=(
                self._average(
                    result.completion_tokens
                    for result in results
                )
            ),
            average_tokens_per_second=(
                self._average(
                    result.tokens_per_second
                    for result in results
                )
            ),
        )

    @staticmethod
    def _average(
        values,
    ) -> float | None:

        values = [
            value
            for value in values
            if value is not None
        ]

        if not values:
            return None

        return sum(values) / len(values)