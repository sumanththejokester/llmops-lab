from dataclasses import dataclass

from app.evaluation.agent_trajectory import AgentTrajectory


@dataclass(frozen=True)
class TrajectoryMetrics:
    step_count: int
    tool_call_count: int
    tool_failure_count: int
    success: bool
    completed: bool
    total_duration_ms: float | None
    tool_success_rate: float | None


def calculate_trajectory_metrics(
    trajectory: AgentTrajectory,
) -> TrajectoryMetrics:

    durations = [
        step.duration_ms
        for step in trajectory.steps
        if step.duration_ms is not None
    ]

    total_duration_ms = (
        sum(durations)
        if durations
        else None
    )

    tool_call_count = trajectory.tool_call_count
    tool_failure_count = trajectory.tool_failure_count

    tool_success_rate = (
        (tool_call_count - tool_failure_count)
        / tool_call_count
        if tool_call_count > 0
        else None
    )

    return TrajectoryMetrics(
        step_count=trajectory.step_count,
        tool_call_count=tool_call_count,
        tool_failure_count=tool_failure_count,
        success=trajectory.success,
        completed=trajectory.completed,
        total_duration_ms=total_duration_ms,
        tool_success_rate=tool_success_rate,
    )