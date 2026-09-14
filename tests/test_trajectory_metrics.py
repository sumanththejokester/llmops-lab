from datetime import datetime, timezone, timedelta

from app.agent.models import AgentStep, ToolCall
from app.evaluation.agent_trajectory import AgentTrajectory
from app.evaluation.trajectory_metrics import (
    calculate_trajectory_metrics,
)


def test_trajectory_metrics():

    start = datetime.now(timezone.utc)

    step1 = AgentStep(
        step_number=1,
        tool_call=ToolCall(
            tool_name="calculator",
            arguments={"expression": "10 + 20"},
        ),
        tool_output=30,
        started_at=start,
        ended_at=start + timedelta(seconds=1),
    )

    step2 = AgentStep(
        step_number=2,
        model_output="FINAL 30",
        started_at=start + timedelta(seconds=1),
        ended_at=start + timedelta(seconds=2),
    )

    trajectory = AgentTrajectory(
        input_text="Calculate 10 + 20.",
        steps=[step1, step2],
        final_output="30",
        success=True,
    )

    metrics = calculate_trajectory_metrics(trajectory)

    assert metrics.step_count == 2
    assert metrics.tool_call_count == 1
    assert metrics.tool_failure_count == 0
    assert metrics.success is True
    assert metrics.completed is True
    assert metrics.total_duration_ms == 2000
    assert metrics.tool_success_rate == 1.0


def test_failed_tool_metrics():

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

    metrics = calculate_trajectory_metrics(trajectory)

    assert metrics.step_count == 1
    assert metrics.tool_call_count == 1
    assert metrics.tool_failure_count == 1
    assert metrics.success is False
    assert metrics.completed is False
    assert metrics.tool_success_rate == 0.0


def test_no_tools():

    trajectory = AgentTrajectory(
        input_text="What is the capital of France?",
        final_output="Paris",
        success=True,
    )

    metrics = calculate_trajectory_metrics(trajectory)

    assert metrics.step_count == 0
    assert metrics.tool_call_count == 0
    assert metrics.tool_failure_count == 0
    assert metrics.tool_success_rate is None