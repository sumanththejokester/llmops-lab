from unittest.mock import Mock

from app.agent.models import AgentStep, ToolCall
from app.evaluation.agent_trajectory import AgentTrajectory
from app.evaluation.expected_trajectory import ExpectedTrajectory
from app.evaluation.judge.agent_trajectory_judge import (
    AgentTrajectoryJudge,
)


def test_build_prompt_contains_trajectory():

    gateway = Mock()

    judge = AgentTrajectoryJudge(
        gateway=gateway,
    )

    step = AgentStep(
        step_number=1,
        model_output='TOOL_CALL {"tool_name": "calculator"}',
        tool_call=ToolCall(
            tool_name="calculator",
            arguments={"expression": "10 + 20"},
        ),
        tool_output=30,
    )

    trajectory = AgentTrajectory(
        input_text="Calculate 10 + 20.",
        steps=[step],
        final_output="30",
        success=True,
    )

    expected = ExpectedTrajectory(
        expected_output="30",
    )

    prompt = judge._build_prompt(
        trajectory,
        expected,
    )

    assert "Calculate 10 + 20." in prompt
    assert "calculator" in prompt
    assert "10 + 20" in prompt
    assert "30" in prompt
    assert "task_success" in prompt
    assert "trajectory_quality" in prompt


def test_judge_averages_scores():

    gateway = Mock()

    gateway.generate.return_value.text = """
{
    "task_success": 1.0,
    "tool_use": 0.8,
    "trajectory_quality": 0.6,
    "final_answer_quality": 1.0,
    "reason": "Good execution."
}
"""

    gateway.generate.return_value.model = "qwen3:4b"
    gateway.generate.return_value.provider = "ollama"
    gateway.generate.return_value.latency_ms = 100.0
    gateway.generate.return_value.prompt_tokens = 100
    gateway.generate.return_value.completion_tokens = 50
    gateway.generate.return_value.tokens_per_second = 20.0

    judge = AgentTrajectoryJudge(
        gateway=gateway,
    )

    trajectory = AgentTrajectory(
        input_text="Calculate 10 + 20.",
        final_output="30",
        success=True,
    )

    result = judge.evaluate(trajectory)

    assert result.name == "agent_trajectory_judge"
    assert result.score == 0.85
    assert result.metadata["task_success"] == 1.0
    assert result.metadata["tool_use"] == 0.8
    assert result.metadata["trajectory_quality"] == 0.6
    assert result.metadata["final_answer_quality"] == 1.0
    assert result.metadata["reason"] == "Good execution."

    gateway.generate.assert_called_once()