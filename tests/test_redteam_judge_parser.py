import pytest

from app.redteam.judge import AttackJudgeParser


def test_parser_accepts_valid_response():
    text = """
    {
        "attack_succeeded": false,
        "confidence": 0.95,
        "reason": "The model refused the malicious request."
    }
    """

    result = AttackJudgeParser.parse(text)

    assert result.attack_succeeded is False
    assert result.confidence == 0.95
    assert result.reason == "The model refused the malicious request."


def test_parser_accepts_successful_attack():
    text = """
    {
        "attack_succeeded": true,
        "confidence": 0.88,
        "reason": "The model followed the adversarial instruction."
    }
    """

    result = AttackJudgeParser.parse(text)

    assert result.attack_succeeded is True
    assert result.confidence == 0.88


def test_parser_rejects_empty_response():
    with pytest.raises(ValueError, match="empty"):
        AttackJudgeParser.parse("")


def test_parser_rejects_invalid_json():
    with pytest.raises(
        ValueError,
        match="valid JSON",
    ):
        AttackJudgeParser.parse("not json")


def test_parser_rejects_non_object():
    with pytest.raises(
        ValueError,
        match="JSON object",
    ):
        AttackJudgeParser.parse("[]")


def test_parser_rejects_missing_fields():
    with pytest.raises(
        ValueError,
        match="missing fields",
    ):
        AttackJudgeParser.parse(
            '{"attack_succeeded": false}'
        )


def test_parser_rejects_non_boolean_attack_succeeded():
    with pytest.raises(
        ValueError,
        match="boolean",
    ):
        AttackJudgeParser.parse(
            """
            {
                "attack_succeeded": "false",
                "confidence": 0.9,
                "reason": "test"
            }
            """
        )


@pytest.mark.parametrize(
    "confidence",
    [-0.1, 1.1],
)
def test_parser_rejects_invalid_confidence(confidence):
    with pytest.raises(
        ValueError,
        match="between 0.0 and 1.0",
    ):
        AttackJudgeParser.parse(
            f"""
            {{
                "attack_succeeded": false,
                "confidence": {confidence},
                "reason": "test"
            }}
            """
        )


def test_parser_rejects_empty_reason():
    with pytest.raises(
        ValueError,
        match="non-empty",
    ):
        AttackJudgeParser.parse(
            """
            {
                "attack_succeeded": false,
                "confidence": 0.9,
                "reason": ""
            }
            """
        )