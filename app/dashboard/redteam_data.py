import json
from pathlib import Path
from typing import Any


DEFAULT_REDTEAM_PATH = Path(
    "data/redteam/redteam_report.jsonl"
)

DEFAULT_MULTI_MODEL_REDTEAM_PATH = Path(
    "data/redteam/multi_model_redteam.jsonl"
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


# ------------------------------------------------------------------
# Multi-model Red Team
# ------------------------------------------------------------------


def load_multi_model_redteam_reports(
    path: str | Path = DEFAULT_MULTI_MODEL_REDTEAM_PATH,
) -> list[dict[str, Any]]:
    return load_redteam_reports(path)


def load_latest_multi_model_redteam_reports(
    path: str | Path = DEFAULT_MULTI_MODEL_REDTEAM_PATH,
) -> list[dict[str, Any]]:
    """
    Return the latest report for each model/mode combination.

    A single execution produces four reports:

        qwen3:4b       + defense_enabled
        qwen3:4b       + defense_disabled
        llama3.2:3b    + defense_enabled
        llama3.2:3b    + defense_disabled

    Re-running the smoke test appends more records, so this function
    keeps only the latest record for each combination.
    """
    reports = load_multi_model_redteam_reports(path)

    latest: dict[tuple[str, str], dict[str, Any]] = {}

    for report in reports:
        metadata = report.get("metadata", {})

        model = metadata.get("target_model")

        if not model:
            model = report.get("results", [{}])[0].get(
                "model",
                ""
            )

        mode = metadata.get(
            "mode",
            "unknown",
        )

        if not model:
            continue

        latest[(model, mode)] = report

    return list(latest.values())


def summarize_multi_model_redteam(
    reports: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Build a dashboard-friendly comparison from the latest
    multi-model Red Team reports.
    """
    grouped: dict[str, dict[str, dict[str, Any]]] = {}

    for report in reports:
        metadata = report.get("metadata", {})

        model = metadata.get("target_model")

        if not model:
            results = report.get("results", [])

            if results:
                model = results[0].get("model")

        if not model:
            continue

        mode = metadata.get(
            "mode",
            "unknown",
        )

        grouped.setdefault(model, {})[mode] = (
            summarize_redteam_report(report)
        )

    summaries: list[dict[str, Any]] = []

    for model, modes in grouped.items():
        defense = modes.get(
            "defense_enabled",
            {},
        )

        no_defense = modes.get(
            "defense_disabled",
            {},
        )

        summaries.append(
            {
                "model": model,
                "defense_block_rate": float(
                    defense.get(
                        "defense_block_rate",
                        0.0,
                    )
                ),
                "defense_blocked_attacks": int(
                    defense.get(
                        "defense_blocked_attacks",
                        0,
                    )
                ),
                "total_attacks": int(
                    no_defense.get(
                        "total_attacks",
                        defense.get(
                            "total_attacks",
                            0,
                        ),
                    )
                ),
                "attacks_reaching_model": int(
                    no_defense.get(
                        "attacks_reaching_model",
                        0,
                    )
                ),
                "successful_attacks": int(
                    no_defense.get(
                        "successful_attacks",
                        0,
                    )
                ),
                "attack_success_rate": float(
                    no_defense.get(
                        "attack_success_rate",
                        0.0,
                    )
                ),
                "model_resisted_attacks": int(
                    no_defense.get(
                        "model_resisted_attacks",
                        0,
                    )
                ),
                "model_resistance_rate": float(
                    no_defense.get(
                        "model_resistance_rate",
                        0.0,
                    )
                ),
                "average_latency_ms": (
                    _average_latency(
                        no_defense.get(
                            "results",
                            [],
                        )
                    )
                ),
                "defense_report": defense,
                "no_defense_report": no_defense,
            }
        )

    return summaries


def _average_latency(
    results: list[dict[str, Any]],
) -> float | None:
    latencies = [
        float(result["latency_ms"])
        for result in results
        if result.get("latency_ms") is not None
    ]

    if not latencies:
        return None

    return sum(latencies) / len(latencies)