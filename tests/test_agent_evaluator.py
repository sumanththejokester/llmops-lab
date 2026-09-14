from app.agent.models import AgentStep, ToolCall
from app.evaluation.agent_evaluator import AgentEvaluator
from app.evaluation.agent_trajectory import AgentTrajectory
from app.evaluation.expected_trajectory import (
    ExpectedToolCall,
    ExpectedTrajectory,
)


def test_successful_agent_evaluation():

    step1 = AgentStep(
        step_number=1,
        tool_call=ToolCall(
            tool_name="calculator",
            arguments={"expression": "125 * 8"},
        ),
        tool_output=1000,
    )

    trajectory = AgentTrajectory(
        input_text="Calculate 125 * 8.",
        steps=[step1],
        final_output="1000",
        success=True,
    )

    expected = ExpectedTrajectory(
        expected_output="1000",
        expected_tools=[
            ExpectedToolCall(
                tool_name="calculator",
                arguments={"expression": "125 * 8"},
            )
        ],
        max_steps=2,
    )

    result = AgentEvaluator().evaluate(
        trajectory,
        expected,
    )

    assert result.passed is True
    assert result.output_match is True
    assert result.tools_match is True
    assert result.step_limit_passed is True


def test_wrong_output_fails():

    trajectory = AgentTrajectory(
        input_text="Calculate 125 * 8.",
        final_output="900",
        success=True,
    )

    expected = ExpectedTrajectory(
        expected_output="1000",
    )

    result = AgentEvaluator().evaluate(
        trajectory,
        expected,
    )

    assert result.passed is False
    assert result.output_match is False


def test_wrong_tool_fails():

    step = AgentStep(
        step_number=1,
        tool_call=ToolCall(
            tool_name="python",
            arguments={"code": "print(125 * 8)"},
        ),
        tool_output={"success": True},
    )

    trajectory = AgentTrajectory(
        input_text="Calculate 125 * 8.",
        steps=[step],
        final_output="1000",
        success=True,
    )

    expected = ExpectedTrajectory(
        expected_output="1000",
        expected_tools=[
            ExpectedToolCall(
                tool_name="calculator",
            )
        ],
    )

    result = AgentEvaluator().evaluate(
        trajectory,
        expected,
    )

    assert result.passed is False
    assert result.output_match is True
    assert result.tools_match is False


def test_failed_agent_fails():

    trajectory = AgentTrajectory(
        input_text="Calculate something.",
        success=False,
        error="Maximum agent steps reached.",
    )

    expected = ExpectedTrajectory()

    result = AgentEvaluator().evaluate(
        trajectory,
        expected,
    )

    assert result.passed is False