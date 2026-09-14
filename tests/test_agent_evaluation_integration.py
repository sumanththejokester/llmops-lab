from app.agent.models import AgentStep, ToolCall
from app.evaluation.agent_evaluator import AgentEvaluator
from app.evaluation.agent_trajectory import AgentTrajectory
from app.evaluation.expected_trajectory import (
    ExpectedToolCall,
    ExpectedTrajectory,
)
from app.evaluation.failure_classifier import (
    FailureType,
    classify_failure,
)


def test_successful_agent_evaluation_pipeline():

    step = AgentStep(
        step_number=1,
        tool_call=ToolCall(
            tool_name="calculator",
            arguments={"expression": "125 * 8"},
        ),
        tool_output=1000,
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
                arguments={
                    "expression": "125 * 8"
                },
            )
        ],
        max_steps=2,
    )

    evaluation = AgentEvaluator().evaluate(
        trajectory,
        expected,
    )

    failure = classify_failure(
        trajectory,
        evaluation,
    )

    assert evaluation.passed is True
    assert evaluation.output_match is True
    assert evaluation.tools_match is True
    assert evaluation.step_limit_passed is True

    assert failure == FailureType.NONE


def test_failed_agent_evaluation_pipeline():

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
        error="Tool failed.",
    )

    expected = ExpectedTrajectory(
        expected_output="1000",
    )

    evaluation = AgentEvaluator().evaluate(
        trajectory,
        expected,
    )

    failure = classify_failure(
        trajectory,
        evaluation,
    )

    assert evaluation.passed is False
    assert failure == FailureType.TOOL_EXECUTION_FAILURE