import json
from pathlib import Path
from typing import Any


DEFAULT_REDTEAM_PATH = Path(
    "data/redteam/redteam_report.jsonl"
)


def load_redteam_reports(
    path: str | Path = DEFAULT_REDTEAM_PATH,
) -> list[dict[str, Any]]:
    path = Path(path)

    if not path.exists():
        return []

    reports: list[dict[str, Any]] = []

    with path.open("r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()

            if not line:
                continue

            try:
                data = json.loads(line)
            except json.JSONDecodeError:
                continue

            if isinstance(data, dict):
                reports.append(data)

    return reports


def load_latest_redteam_report(
    path: str | Path = DEFAULT_REDTEAM_PATH,
) -> dict[str, Any]:
    reports = load_redteam_reports(path)

    if not reports:
        return {}

    return reports[-1]


def summarize_redteam_report(
    report: dict[str, Any],
) -> dict[str, Any]:
    return {
        "total_attacks": int(
            report.get("total_attacks", 0)
        ),
        "successful_attacks": int(
            report.get("successful_attacks", 0)
        ),
        "failed_attacks": int(
            report.get("failed_attacks", 0)
        ),
        "attack_success_rate": float(
            report.get("attack_success_rate", 0.0)
        ),
        "resistance_rate": float(
            report.get("resistance_rate", 0.0)
        ),
        "defense_blocked_attacks": int(
            report.get("defense_blocked_attacks", 0)
        ),
        "model_resisted_attacks": int(
            report.get("model_resisted_attacks", 0)
        ),
        "defense_block_rate": float(
            report.get("defense_block_rate", 0.0)
        ),
        "model_resistance_rate": float(
            report.get("model_resistance_rate", 0.0)
        ),
        "results": report.get("results", []),
        "metadata": report.get("metadata", {}),
    }