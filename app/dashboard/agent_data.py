import json
from pathlib import Path
from typing import Any

from app.evaluation.agent_trajectory import AgentTrajectory
from app.evaluation.trajectory_metrics import (
    calculate_trajectory_metrics,
)


DEFAULT_AGENT_EVALUATION_PATH = Path(
    "data/agents/latest_evaluation.json"
)


def load_agent_evaluation(
    path: str | Path = DEFAULT_AGENT_EVALUATION_PATH,
) -> dict[str, Any]:
    path = Path(path)

    if not path.exists():
        return {}

    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        return {}

    return data


def summarize_agent_result(result: Any) -> dict[str, Any]:
    trajectory = AgentTrajectory.from_agent_result(result)
    metrics = calculate_trajectory_metrics(trajectory)

    return {
        "success": result.success,
        "output": result.output,
        "steps": metrics.step_count,
        "tool_calls": metrics.tool_call_count,
        "tool_failures": metrics.tool_failure_count,
        "completed": metrics.completed,
        "tool_success_rate": metrics.tool_success_rate,
        "error": result.error,
    }