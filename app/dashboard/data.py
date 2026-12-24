import json
from pathlib import Path
from typing import Any

from app.core.config import settings

DEFAULT_RUN_LOG = Path(settings.run_log_path)


def load_runs(path: str | Path = DEFAULT_RUN_LOG) -> list[dict[str, Any]]:
    """Load all valid run records from the JSONL run log."""
    path = Path(path)

    if not path.exists():
        return []

    runs: list[dict[str, Any]] = []

    with path.open("r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()

            if not line:
                continue

            try:
                runs.append(json.loads(line))
            except json.JSONDecodeError:
                continue

    return runs


def load_recent_runs(
    path: str | Path = DEFAULT_RUN_LOG,
    limit: int = 50,
) -> list[dict[str, Any]]:
    """Load the most recent runs."""
    runs = load_runs(path)
    return runs[-limit:]

def normalize_run(run: dict[str, Any]) -> dict[str, Any]:
    """Normalize different historical run schemas for dashboard use."""
    result = run.get("result")

    if not isinstance(result, dict):
        result = {}

    return {
        "run_id": run.get("run_id", ""),
        "trace_id": run.get("trace_id", ""),
        "started_at": run.get("started_at", ""),
        "status": run.get("status", "unknown"),
        "error": run.get("error"),
        "model": run.get(
            "model",
            result.get("model", "unknown"),
        ),
        "provider": run.get(
            "provider",
            result.get("provider", "unknown"),
        ),
        "latency_ms": result.get("latency_ms"),
        "prompt_tokens": result.get("prompt_tokens"),
        "completion_tokens": result.get("completion_tokens"),
        "tokens_per_second": (
            result.get("completion_tokens")
            / (result.get("eval_duration_ms") / 1000)
            if result.get("completion_tokens") is not None
            and result.get("eval_duration_ms")
            else None
        ),
        "prompt": run.get("prompt", ""),
        "output": result.get("text"),
        "trace": (
            run.get("metadata").get("trace")
            if isinstance(run.get("metadata"), dict)
            else None
        ),
    }
