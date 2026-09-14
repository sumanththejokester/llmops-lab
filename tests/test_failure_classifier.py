from app.agent.models import AgentStep, ToolCall
from app.evaluation.agent_evaluator import (
    AgentEvaluator,
)
from app.evaluation.expected_trajectory import (
    ExpectedToolCall,
    ExpectedTrajectory,
)
from app.evaluation.failure_classifier import (
    FailureType,
    classify_failure,
)
from app.evaluation.agent_trajectory import (
    AgentTrajectory,
)


def evaluate(trajectory, expected):
    return AgentEvaluator().evaluate(
        trajectory,
        expected,
    )


def test_no_failure():

    trajectory = AgentTrajectory(
        input_text="Calculate 10 + 20.",
        final_output="30",
        success=True,
    )

    expected = ExpectedTrajectory(
        expected_output="30",
    )

    evaluation = evaluate(trajectory, expected)

    assert classify_failure(
        trajectory,
        evaluation,
    ) == FailureType.NONE


def test_output_failure():

    trajectory = AgentTrajectory(
        input_text="Calculate 10 + 20.",
        final_output="50",
        success=True,
    )

    expected = ExpectedTrajectory(
        expected_output="30",
    )

    evaluation = evaluate(trajectory, expected)

    assert classify_failure(
        trajectory,
        evaluation,
    ) == FailureType.OUTPUT_FAILURE


def test_tool_selection_failure():

    step = AgentStep(
        step_number=1,
        tool_call=ToolCall(
            tool_name="python",
            arguments={"code": "print(10 + 20)"},
        ),
    )

    trajectory = AgentTrajectory(
        input_text="Calculate 10 + 20.",
        steps=[step],
        final_output="30",
        success=True,
    )

    expected = ExpectedTrajectory(
        expected_output="30",
        expected_tools=[
            ExpectedToolCall(
                tool_name="calculator",
            )
        ],
    )

    evaluation = evaluate(trajectory, expected)

    assert classify_failure(
        trajectory,
        evaluation,
    ) == FailureType.TOOL_SELECTION_FAILURE


def test_tool_execution_failure():

    step = AgentStep(
        step_number=1,
        tool_call=ToolCall(
            tool_name="calculator",
            arguments={"expression": "bad"},
        ),
        error="ValueError",
    )

    trajectory = AgentTrajectory(
        input_text="Calculate something.",
        steps=[step],
        success=False,
    )

    expected = ExpectedTrajectory()

    evaluation = evaluate(trajectory, expected)

    assert classify_failure(
        trajectory,
        evaluation,
    ) == FailureType.TOOL_EXECUTION_FAILURE


def test_step_limit_failure():

    trajectory = AgentTrajectory(
        input_text="Solve this.",
        success=False,
        error="Maximum agent steps reached.",
    )

    expected = ExpectedTrajectory(
        max_steps=2,
    )

    evaluation = evaluate(trajectory, expected)

    assert classify_failure(
        trajectory,
        evaluation,
    ) == FailureType.STEP_LIMIT_FAILURE