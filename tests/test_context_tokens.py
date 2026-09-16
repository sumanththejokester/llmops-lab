import pytest

from app.rag.context.tokens import ApproximateTokenEstimator


def test_empty_text_has_zero_tokens():
    estimator = ApproximateTokenEstimator()

    assert estimator.estimate("") == 0


def test_token_estimate_is_positive_for_nonempty_text():
    estimator = ApproximateTokenEstimator()

    assert estimator.estimate("hello") >= 1


def test_token_estimate_is_approximately_character_based():
    estimator = ApproximateTokenEstimator()

    text = "a" * 400

    assert estimator.estimate(text) == 100


def test_token_estimate_scales_with_text_length():
    estimator = ApproximateTokenEstimator()

    short = estimator.estimate("a" * 100)
    long = estimator.estimate("a" * 400)

    assert long > short


def test_invalid_text_type():
    estimator = ApproximateTokenEstimator()

    with pytest.raises(TypeError):
        estimator.estimate(123)