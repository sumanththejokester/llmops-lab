import pytest

from app.agent.models import ToolCall
from app.agent.parser import AgentResponseParser


def test_parse_final_answer():
    parser = AgentResponseParser()

    result = parser.parse("FINAL The answer is 42.")

    assert result.final_answer == "The answer is 42."
    assert result.tool_call is None


def test_parse_tool_call():
    parser = AgentResponseParser()

    result = parser.parse(
        'TOOL_CALL {"tool_name": "calculator", '
        '"arguments": {"expression": "10 + 20"}}'
    )

    assert result.final_answer is None
    assert result.tool_call == ToolCall(
        tool_name="calculator",
        arguments={"expression": "10 + 20"},
    )


def test_parse_tool_call_with_call_id():
    parser = AgentResponseParser()

    result = parser.parse(
        'TOOL_CALL {"tool_name": "calculator", '
        '"arguments": {"expression": "2 + 2"}, '
        '"call_id": "call-123"}'
    )

    assert result.tool_call.call_id == "call-123"


def test_tool_call_defaults_to_empty_arguments():
    parser = AgentResponseParser()

    result = parser.parse(
        'TOOL_CALL {"tool_name": "calculator"}'
    )

    assert result.tool_call.arguments == {}


def test_rejects_empty_response():
    parser = AgentResponseParser()

    with pytest.raises(ValueError, match="must not be empty"):
        parser.parse("")


def test_rejects_unknown_response_type():
    parser = AgentResponseParser()

    with pytest.raises(
        ValueError,
        match="TOOL_CALL or FINAL",
    ):
        parser.parse("I don't know.")


def test_rejects_invalid_tool_json():
    parser = AgentResponseParser()

    with pytest.raises(ValueError, match="Invalid TOOL_CALL JSON"):
        parser.parse("TOOL_CALL {invalid json}")


def test_rejects_non_object_tool_payload():
    parser = AgentResponseParser()

    with pytest.raises(
        ValueError,
        match="JSON object",
    ):
        parser.parse('TOOL_CALL ["calculator"]')


def test_rejects_missing_tool_name():
    parser = AgentResponseParser()

    with pytest.raises(ValueError, match="tool_name"):
        parser.parse(
            'TOOL_CALL {"arguments": {}}'
        )


def test_rejects_non_string_tool_name():
    parser = AgentResponseParser()

    with pytest.raises(ValueError, match="string tool_name"):
        parser.parse(
            'TOOL_CALL {"tool_name": 123}'
        )


def test_rejects_non_object_arguments():
    parser = AgentResponseParser()

    with pytest.raises(
        ValueError,
        match="arguments must be an object",
    ):
        parser.parse(
            'TOOL_CALL {"tool_name": "calculator", '
            '"arguments": "10 + 20"}'
        )


def test_rejects_empty_final_answer():
    parser = AgentResponseParser()

    with pytest.raises(
        ValueError,
        match="must contain an answer",
    ):
        parser.parse("FINAL")


def test_rejects_non_string_input():
    parser = AgentResponseParser()

    with pytest.raises(TypeError, match="string"):
        parser.parse(123)
        
def test_parser_handles_qwen_think_block():
    parser = AgentResponseParser()

    response = """<think>
I need to calculate the expression.
</think>

TOOL_CALL {"tool_name": "calculator", "arguments": {"expression": "125 * 8"}}"""

    parsed = parser.parse(response)

    assert parsed.tool_call is not None
    assert parsed.tool_call.tool_name == "calculator"
    assert parsed.tool_call.arguments == {
        "expression": "125 * 8"
    }


def test_parser_handles_think_block_before_final():
    parser = AgentResponseParser()

    response = """<think>
I know the answer directly.
</think>

FINAL The answer is 1000."""

    parsed = parser.parse(response)

    assert parsed.final_answer == "The answer is 1000."
    
def test_parser_handles_reasoning_before_tool_call_without_think_tags():
    parser = AgentResponseParser()

    response = """Let me calculate this using Python.

TOOL_CALL {"tool_name": "python", "arguments": {"code": "print(2 + 3)"}}"""

    parsed = parser.parse(response)

    assert parsed.tool_call is not None
    assert parsed.tool_call.tool_name == "python"
    assert parsed.tool_call.arguments == {
        "code": "print(2 + 3)"
    }


def test_parser_rejects_incidental_final_in_reasoning():
    parser = AgentResponseParser()

    with pytest.raises(ValueError):
        parser.parse("I considered FINAL Paris, but no action was produced.")


def test_parser_rejects_conflicting_protocol_actions():
    parser = AgentResponseParser()

    with pytest.raises(ValueError, match="exactly one"):
        parser.parse("FINAL first\nTOOL_CALL {\"tool_name\": \"calculator\"}")


def test_parser_rejects_unexpected_tool_fields():
    parser = AgentResponseParser()

    with pytest.raises(ValueError, match="unexpected fields"):
        parser.parse(
            'TOOL_CALL {"tool_name": "calculator", "extra": true}'
        )
