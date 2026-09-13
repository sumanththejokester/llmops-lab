from datetime import datetime, timezone

import pytest

from app.agent.models import (
    AgentResult,
    AgentState,
    AgentStep,
    ToolCall,
)


def test_tool_call():
    call = ToolCall(
        tool_name="calculator",
        arguments={
            "expression": "2 + 2"
        },
        call_id="call-1",
    )

    assert call.tool_name == "calculator"
    assert call.arguments["expression"] == "2 + 2"
    assert call.call_id == "call-1"


def test_tool_call_defaults():
    call = ToolCall(
        tool_name="calculator"
    )

    assert call.arguments == {}
    assert call.call_id is None


def test_tool_call_rejects_empty_name():
    with pytest.raises(
        ValueError,
        match="tool_name must not be empty",
    ):
        ToolCall(tool_name="")


def test_tool_call_is_immutable():
    call = ToolCall(
        tool_name="calculator"
    )

    with pytest.raises(AttributeError):
        call.tool_name = "python"


def test_agent_step_defaults():
    step = AgentStep(
        step_number=1
    )

    assert step.step_number == 1
    assert step.input_text is None
    assert step.model_output is None
    assert step.tool_call is None
    assert step.tool_output is None
    assert step.error is None
    assert step.completed is False
    assert step.duration_ms is None


def test_agent_step_duration():
    started = datetime(
        2026,
        1,
        1,
        tzinfo=timezone.utc,
    )

    ended = datetime(
        2026,
        1,
        1,
        0,
        0,
        1,
        tzinfo=timezone.utc,
    )

    step = AgentStep(
        step_number=1,
        started_at=started,
        ended_at=ended,
    )

    assert step.completed is True
    assert step.duration_ms == 1000.0


def test_agent_state():
    state = AgentState(
        input_text="What is 2 + 2?"
    )

    assert state.input_text == "What is 2 + 2?"
    assert state.messages == []
    assert state.steps == []
    assert state.finished is False
    assert state.final_output is None
    assert state.step_count == 0


def test_agent_state_add_step():
    state = AgentState(
        input_text="What is 2 + 2?"
    )

    step = AgentStep(
        step_number=1
    )

    state.add_step(step)

    assert state.step_count == 1
    assert state.steps[0] is step


def test_agent_result():
    step = AgentStep(
        step_number=1,
        tool_call=ToolCall(
            tool_name="calculator"
        ),
    )

    result = AgentResult(
        input_text="What is 2 + 2?",
        output="4",
        success=True,
        steps=[step],
    )

    assert result.output == "4"
    assert result.success is True
    assert result.step_count == 1
    assert result.tool_call_count == 1


def test_agent_result_without_tool_calls():
    result = AgentResult(
        input_text="Hello",
        output="Hi",
        success=True,
    )

    assert result.step_count == 0
    assert result.tool_call_count == 0