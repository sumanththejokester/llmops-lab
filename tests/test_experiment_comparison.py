import pytest

from app.experiments.comparison import PromptComparator
from app.experiments.models import (
    PromptCaseResult,
    PromptExperimentResult,
)
from app.experiments.report import PromptVariantSummary


def test_compare_prompt_variants():

    summaries = [
        PromptVariantSummary(
            prompt_variant="concise",
            total_cases=10,
            average_score=0.80,
            pass_rate=0.80,
            average_latency_ms=100.0,
            average_prompt_tokens=20.0,
            average_completion_tokens=30.0,
            average_tokens_per_second=15.0,
        ),
        PromptVariantSummary(
            prompt_variant="detailed",
            total_cases=10,
            average_score=0.90,
            pass_rate=0.90,
            average_latency_ms=150.0,
            average_prompt_tokens=30.0,
            average_completion_tokens=30.0,
            average_tokens_per_second=12.0,
        ),
    ]

    comparisons = PromptComparator.compare(
        summaries
    )

    assert len(comparisons) == 2

    assert comparisons[0].prompt_variant == "concise"
    assert comparisons[0].average_score == 0.80

    assert comparisons[1].prompt_variant == "detailed"
    assert comparisons[1].average_score == 0.90


def test_rank_by_score():

    summaries = [
        PromptVariantSummary(
            prompt_variant="prompt-a",
            total_cases=10,
            average_score=0.70,
            pass_rate=0.70,
            average_latency_ms=100.0,
            average_prompt_tokens=20.0,
            average_completion_tokens=30.0,
            average_tokens_per_second=15.0,
        ),
        PromptVariantSummary(
            prompt_variant="prompt-b",
            total_cases=10,
            average_score=0.95,
            pass_rate=0.90,
            average_latency_ms=150.0,
            average_prompt_tokens=20.0,
            average_completion_tokens=30.0,
            average_tokens_per_second=12.0,
        ),
        PromptVariantSummary(
            prompt_variant="prompt-c",
            total_cases=10,
            average_score=0.80,
            pass_rate=0.80,
            average_latency_ms=80.0,
            average_prompt_tokens=20.0,
            average_completion_tokens=30.0,
            average_tokens_per_second=20.0,
        ),
    ]

    comparisons = PromptComparator.compare(
        summaries
    )

    ranked = PromptComparator.rank_by_score(
        comparisons
    )

    assert [
        comparison.prompt_variant
        for comparison in ranked
    ] == [
        "prompt-b",
        "prompt-c",
        "prompt-a",
    ]


def test_best_prompt():

    summaries = [
        PromptVariantSummary(
            prompt_variant="prompt-a",
            total_cases=10,
            average_score=0.80,
            pass_rate=0.80,
            average_latency_ms=100.0,
            average_prompt_tokens=20.0,
            average_completion_tokens=30.0,
            average_tokens_per_second=15.0,
        ),
        PromptVariantSummary(
            prompt_variant="prompt-b",
            total_cases=10,
            average_score=0.95,
            pass_rate=0.90,
            average_latency_ms=150.0,
            average_prompt_tokens=20.0,
            average_completion_tokens=30.0,
            average_tokens_per_second=12.0,
        ),
    ]

    comparisons = PromptComparator.compare(
        summaries
    )

    best = PromptComparator.best_prompt(
        comparisons
    )

    assert best is not None
    assert best.prompt_variant == "prompt-b"
    assert best.average_score == 0.95


def test_best_prompt_empty():

    assert PromptComparator.best_prompt([]) is None


def test_compare_experiment():

    experiment = PromptExperimentResult(
        experiment_id="experiment-1",
        model="fake-model",
        provider="fake",
        prompt_variants=[
            "prompt-a",
            "prompt-b",
        ],
        results=[
            PromptCaseResult(
                case_id="case-1",
                prompt_variant="prompt-a",
                output="Paris",
                evaluation_score=0.8,
                passed=True,
            ),
            PromptCaseResult(
                case_id="case-2",
                prompt_variant="prompt-a",
                output="Paris",
                evaluation_score=0.6,
                passed=True,
            ),
            PromptCaseResult(
                case_id="case-1",
                prompt_variant="prompt-b",
                output="Paris",
                evaluation_score=0.9,
                passed=True,
            ),
        ],
    )

    comparisons = (
        PromptComparator.compare_experiment(
            experiment
        )
    )

    assert len(comparisons) == 2

    assert comparisons[0].prompt_variant == "prompt-a"
    assert comparisons[0].average_score == pytest.approx(
        0.7
    )

    assert comparisons[1].prompt_variant == "prompt-b"
    assert comparisons[1].average_score == 0.9