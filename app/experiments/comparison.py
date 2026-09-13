from dataclasses import dataclass

from app.experiments.models import PromptExperimentResult
from app.experiments.report import (
    PromptExperimentReport,
    PromptVariantSummary,
)


@dataclass(frozen=True)
class PromptComparison:
    prompt_variant: str
    average_score: float
    pass_rate: float
    average_latency_ms: float | None
    average_tokens_per_second: float | None


class PromptComparator:

    @staticmethod
    def compare(
        summaries: list[PromptVariantSummary],
    ) -> list[PromptComparison]:

        return [
            PromptComparison(
                prompt_variant=summary.prompt_variant,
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
    def compare_experiment(
        experiment: PromptExperimentResult,
    ) -> list[PromptComparison]:

        report = PromptExperimentReport(
            experiment
        )

        return PromptComparator.compare(
            report.summaries
        )

    @staticmethod
    def rank_by_score(
        comparisons: list[PromptComparison],
    ) -> list[PromptComparison]:

        return sorted(
            comparisons,
            key=lambda comparison: comparison.average_score,
            reverse=True,
        )

    @staticmethod
    def best_prompt(
        comparisons: list[PromptComparison],
    ) -> PromptComparison | None:

        if not comparisons:
            return None

        return max(
            comparisons,
            key=lambda comparison: comparison.average_score,
        )