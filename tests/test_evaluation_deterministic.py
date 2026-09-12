import pytest

from app.evaluation.deterministic import (
    ContainsEvaluator,
    ExactMatchEvaluator,
    NormalizedExactMatchEvaluator,
    TokenF1Evaluator,
)



def test_exact_match_success():
    evaluator = ExactMatchEvaluator()

    result = evaluator.evaluate(
        input_text="What is 2 + 2?",
        output="4",
        expected_output="4",
    )

    assert result.name == "exact_match"
    assert result.score == 1.0


def test_exact_match_failure():
    evaluator = ExactMatchEvaluator()

    result = evaluator.evaluate(
        input_text="What is 2 + 2?",
        output="5",
        expected_output="4",
    )

    assert result.name == "exact_match"
    assert result.score == 0.0


def test_exact_match_ignores_outer_whitespace():
    evaluator = ExactMatchEvaluator()

    result = evaluator.evaluate(
        input_text="Question",
        output="  answer  ",
        expected_output="answer",
    )

    assert result.score == 1.0


def test_exact_match_requires_expected_output():
    evaluator = ExactMatchEvaluator()

    with pytest.raises(ValueError):
        evaluator.evaluate(
            input_text="Question",
            output="answer",
        )


def test_normalized_exact_match_ignores_case():
    evaluator = NormalizedExactMatchEvaluator()

    result = evaluator.evaluate(
        input_text="Question",
        output="Paris",
        expected_output="paris",
    )

    assert result.name == "normalized_exact_match"
    assert result.score == 1.0


def test_normalized_exact_match_ignores_extra_whitespace():
    evaluator = NormalizedExactMatchEvaluator()

    result = evaluator.evaluate(
        input_text="Question",
        output="The   answer is   Paris.",
        expected_output="the answer is paris.",
    )

    assert result.score == 1.0


def test_normalized_exact_match_failure():
    evaluator = NormalizedExactMatchEvaluator()

    result = evaluator.evaluate(
        input_text="Question",
        output="London",
        expected_output="Paris",
    )

    assert result.score == 0.0


def test_normalized_exact_match_requires_expected_output():
    evaluator = NormalizedExactMatchEvaluator()

    with pytest.raises(ValueError):
        evaluator.evaluate(
            input_text="Question",
            output="answer",
        )


def test_contains_success():
    evaluator = ContainsEvaluator()

    result = evaluator.evaluate(
        input_text="What is the capital of France?",
        output="The capital of France is Paris.",
        expected_output="Paris",
    )

    assert result.name == "contains"
    assert result.score == 1.0


def test_contains_is_case_insensitive():
    evaluator = ContainsEvaluator()

    result = evaluator.evaluate(
        input_text="Question",
        output="The answer is PARIS.",
        expected_output="paris",
    )

    assert result.score == 1.0


def test_contains_failure():
    evaluator = ContainsEvaluator()

    result = evaluator.evaluate(
        input_text="Question",
        output="The answer is London.",
        expected_output="Paris",
    )

    assert result.score == 0.0


def test_contains_requires_expected_output():
    evaluator = ContainsEvaluator()

    with pytest.raises(ValueError):
        evaluator.evaluate(
            input_text="Question",
            output="answer",
        )
        
def test_token_f1_identical_text():
    evaluator = TokenF1Evaluator()

    result = evaluator.evaluate(
        input_text="Question",
        output="Paris is the capital of France",
        expected_output="Paris is the capital of France",
    )

    assert result.name == "token_f1"
    assert result.score == pytest.approx(1.0)
    assert result.metadata["precision"] == pytest.approx(1.0)
    assert result.metadata["recall"] == pytest.approx(1.0)


def test_token_f1_partial_overlap():
    evaluator = TokenF1Evaluator()

    result = evaluator.evaluate(
        input_text="Question",
        output="Paris is the capital",
        expected_output="Paris is the capital of France",
    )

    assert result.name == "token_f1"
    assert result.score > 0.0
    assert result.score < 1.0


def test_token_f1_no_overlap():
    evaluator = TokenF1Evaluator()

    result = evaluator.evaluate(
        input_text="Question",
        output="London",
        expected_output="Paris",
    )

    assert result.name == "token_f1"
    assert result.score == pytest.approx(0.0)


def test_token_f1_handles_duplicate_tokens():
    evaluator = TokenF1Evaluator()

    result = evaluator.evaluate(
        input_text="Question",
        output="Paris Paris",
        expected_output="Paris",
    )

    assert result.score == pytest.approx(2 / 3)


def test_token_f1_empty_output():
    evaluator = TokenF1Evaluator()

    result = evaluator.evaluate(
        input_text="Question",
        output="",
        expected_output="Paris",
    )

    assert result.score == 0.0
    assert result.metadata["precision"] == 0.0
    assert result.metadata["recall"] == 0.0


def test_token_f1_requires_expected_output():
    evaluator = TokenF1Evaluator()

    with pytest.raises(ValueError):
        evaluator.evaluate(
            input_text="Question",
            output="answer",
        )