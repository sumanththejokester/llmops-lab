import pytest

from app.evaluation.judge.parser import (
    JudgeResponseParser,
    JudgeResult,
)


def test_parser_parses_valid_response():

    response = """
    {
        "correctness": 0.9,
        "relevance": 0.8,
        "clarity": 1.0,
        "reason": "The answer is correct and relevant."
    }
    """

    parser = JudgeResponseParser()

    result = parser.parse(response)

    assert isinstance(
        result,
        JudgeResult,
    )

    assert result.correctness == 0.9
    assert result.relevance == 0.8
    assert result.clarity == 1.0

    assert (
        result.reason
        == "The answer is correct and relevant."
    )


def test_parser_calculates_average_score():

    result = JudgeResult(
        correctness=1.0,
        relevance=0.8,
        clarity=0.6,
        reason="Good answer.",
    )

    assert result.score == pytest.approx(
        0.8
    )


def test_parser_rejects_invalid_json():

    parser = JudgeResponseParser()

    with pytest.raises(
        ValueError,
        match="not valid JSON",
    ):
        parser.parse(
            "This is not JSON"
        )


def test_parser_rejects_missing_fields():

    parser = JudgeResponseParser()

    response = """
    {
        "correctness": 0.9,
        "relevance": 0.8
    }
    """

    with pytest.raises(
        ValueError,
        match="missing required fields",
    ):
        parser.parse(response)


def test_parser_rejects_score_above_one():

    parser = JudgeResponseParser()

    response = """
    {
        "correctness": 1.5,
        "relevance": 0.8,
        "clarity": 0.9,
        "reason": "Good answer."
    }
    """

    with pytest.raises(
        ValueError,
        match="between 0 and 1",
    ):
        parser.parse(response)


def test_parser_rejects_negative_score():

    parser = JudgeResponseParser()

    response = """
    {
        "correctness": -0.1,
        "relevance": 0.8,
        "clarity": 0.9,
        "reason": "Good answer."
    }
    """

    with pytest.raises(
        ValueError,
        match="between 0 and 1",
    ):
        parser.parse(response)


def test_parser_rejects_non_numeric_score():

    parser = JudgeResponseParser()

    response = """
    {
        "correctness": "high",
        "relevance": 0.8,
        "clarity": 0.9,
        "reason": "Good answer."
    }
    """

    with pytest.raises(
        ValueError,
        match="must be a number",
    ):
        parser.parse(response)


def test_parser_rejects_non_string_reason():

    parser = JudgeResponseParser()

    response = """
    {
        "correctness": 0.9,
        "relevance": 0.8,
        "clarity": 0.9,
        "reason": 123
    }
    """

    with pytest.raises(
        ValueError,
        match="reason must be a string",
    ):
        parser.parse(response)