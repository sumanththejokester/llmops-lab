from dataclasses import dataclass

from app.experiments.models import (
    PromptCaseResult,
    PromptExperimentResult,
)


@dataclass(frozen=True)
class PromptVariantSummary:
    prompt_variant: str
    total_cases: int
    average_score: float
    pass_rate: float
    average_latency_ms: float | None
    average_prompt_tokens: float | None
    average_completion_tokens: float | None
    average_tokens_per_second: float | None


class PromptExperimentReport:

    def __init__(
        self,
        experiment: PromptExperimentResult,
    ):
        self.experiment = experiment

    @property
    def summaries(
        self,
    ) -> list[PromptVariantSummary]:

        groups: dict[
            str,
            list[PromptCaseResult],
        ] = {}

        for result in self.experiment.results:

            groups.setdefault(
                result.prompt_variant,
                [],
            ).append(result)

        return [
            self._build_summary(
                prompt_variant=prompt_variant,
                results=results,
            )
            for prompt_variant, results
            in groups.items()
        ]

    def _build_summary(
        self,
        prompt_variant: str,
        results: list[PromptCaseResult],
    ) -> PromptVariantSummary:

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

        return PromptVariantSummary(
            prompt_variant=prompt_variant,
            total_cases=total_cases,
            average_score=average_score,
            pass_rate=pass_rate,
            average_latency_ms=self._average(
                result.latency_ms
                for result in results
            ),
            average_prompt_tokens=self._average(
                result.prompt_tokens
                for result in results
            ),
            average_completion_tokens=self._average(
                result.completion_tokens
                for result in results
            ),
            average_tokens_per_second=self._average(
                result.tokens_per_second
                for result in results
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