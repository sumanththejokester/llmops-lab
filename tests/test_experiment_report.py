import pytest

from app.experiments.models import (
    PromptCaseResult,
    PromptExperimentResult,
)
from app.experiments.report import (
    PromptExperimentReport,
)


def test_prompt_experiment_report_creates_summary():

    experiment = PromptExperimentResult(
        experiment_id="experiment-1",
        model="fake-model",
        provider="fake",
        prompt_variants=[
            "concise",
            "detailed",
        ],
        results=[
            PromptCaseResult(
                case_id="case-1",
                prompt_variant="concise",
                output="Paris",
                evaluation_score=1.0,
                passed=True,
                latency_ms=100.0,
                prompt_tokens=10,
                completion_tokens=5,
                tokens_per_second=10.0,
            ),
            PromptCaseResult(
                case_id="case-2",
                prompt_variant="concise",
                output="Paris",
                evaluation_score=0.8,
                passed=True,
                latency_ms=200.0,
                prompt_tokens=20,
                completion_tokens=10,
                tokens_per_second=20.0,
            ),
            PromptCaseResult(
                case_id="case-1",
                prompt_variant="detailed",
                output="Paris",
                evaluation_score=0.6,
                passed=False,
                latency_ms=300.0,
                prompt_tokens=30,
                completion_tokens=15,
                tokens_per_second=30.0,
            ),
        ],
    )

    report = PromptExperimentReport(
        experiment
    )

    summaries = report.summaries

    assert len(summaries) == 2

    concise = summaries[0]

    assert concise.prompt_variant == "concise"
    assert concise.total_cases == 2
    assert concise.average_score == pytest.approx(
        0.9
    )
    assert concise.pass_rate == 1.0
    assert concise.average_latency_ms == 150.0
    assert concise.average_prompt_tokens == 15.0
    assert concise.average_completion_tokens == 7.5
    assert concise.average_tokens_per_second == 15.0

    detailed = summaries[1]

    assert detailed.prompt_variant == "detailed"
    assert detailed.total_cases == 1
    assert detailed.average_score == 0.6
    assert detailed.pass_rate == 0.0
    assert detailed.average_latency_ms == 300.0
    assert detailed.average_prompt_tokens == 30.0
    assert detailed.average_completion_tokens == 15.0
    assert detailed.average_tokens_per_second == 30.0