from app.agent.models import AgentResult, AgentStep, ToolCall
from app.evaluation.agent_trajectory import AgentTrajectory


def test_trajectory_from_agent_result():
    step = AgentStep(
        step_number=1,
        tool_call=ToolCall(
            tool_name="calculator",
            arguments={"expression": "125 * 8"},
        ),
        tool_output=1000,
    )

    result = AgentResult(
        input_text="Calculate 125 * 8.",
        output="1000",
        success=True,
        steps=[step],
    )

    trajectory = AgentTrajectory.from_agent_result(result)

    assert trajectory.input_text == "Calculate 125 * 8."
    assert trajectory.final_output == "1000"
    assert trajectory.success is True
    assert trajectory.step_count == 1
    assert trajectory.tool_call_count == 1
    assert trajectory.tool_failure_count == 0
    assert trajectory.completed is True


def test_trajectory_counts_tool_failures():
    failed_step = AgentStep(
        step_number=1,
        tool_call=ToolCall(
            tool_name="calculator",
            arguments={"expression": "bad"},
        ),
        error="ValueError: invalid expression",
    )

    trajectory = AgentTrajectory(
        input_text="Calculate something.",
        steps=[failed_step],
        success=False,
        error="tool failed",
    )

    assert trajectory.step_count == 1
    assert trajectory.tool_call_count == 1
    assert trajectory.tool_failure_count == 1
    assert trajectory.completed is False


def test_empty_trajectory():
    trajectory = AgentTrajectory(
        input_text="Hello",
    )

    assert trajectory.step_count == 0
    assert trajectory.tool_call_count == 0
    assert trajectory.tool_failure_count == 0
    assert trajectory.completed is False