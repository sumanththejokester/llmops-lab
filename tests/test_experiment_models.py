from app.experiments.models import (
    PromptCaseResult,
    PromptExperimentResult,
    PromptVariant,
)


def test_prompt_variant():

    variant = PromptVariant(
        name="concise",
        template=(
            "Answer the question briefly:\n\n"
            "{input}"
        ),
    )

    assert variant.name == "concise"

    assert "{input}" in variant.template

    assert variant.metadata == {}


def test_prompt_case_result():

    result = PromptCaseResult(
        case_id="case-1",
        prompt_variant="concise",
        output="Paris",
        evaluation_score=1.0,
        passed=True,
        latency_ms=100.0,
        prompt_tokens=20,
        completion_tokens=5,
        tokens_per_second=10.0,
    )

    assert result.case_id == "case-1"
    assert result.prompt_variant == "concise"
    assert result.output == "Paris"
    assert result.evaluation_score == 1.0
    assert result.passed is True
    assert result.latency_ms == 100.0
    assert result.prompt_tokens == 20
    assert result.completion_tokens == 5
    assert result.tokens_per_second == 10.0


def test_prompt_experiment_result():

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
            ),
            PromptCaseResult(
                case_id="case-1",
                prompt_variant="detailed",
                output="Paris is the capital of France.",
                evaluation_score=1.0,
                passed=True,
            ),
        ],
    )

    assert experiment.experiment_id == "experiment-1"

    assert experiment.model == "fake-model"

    assert experiment.provider == "fake"

    assert experiment.prompt_variants == [
        "concise",
        "detailed",
    ]

    assert experiment.total_cases == 2

def test_prompt_variant_renders_input():

    variant = PromptVariant(
        name="concise",
        template=(
            "Answer the question briefly:\n\n"
            "{input}"
        ),
    )

    rendered = variant.render(
        "What is the capital of France?"
    )

    assert rendered == (
        "Answer the question briefly:\n\n"
        "What is the capital of France?"
    )
