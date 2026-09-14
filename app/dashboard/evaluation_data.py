import json
from pathlib import Path
from typing import Any


DEFAULT_EVALUATION_PATH = Path(
    "data/evaluation/judge_calibration.json"
)

DEFAULT_REGRESSION_BASELINE_PATH = Path(
    "data/regression/baseline.json"
)

DEFAULT_REGRESSION_PASS_PATH = Path(
    "data/regression/baseline_pass_report.json"
)

DEFAULT_REGRESSION_FAIL_PATH = Path(
    "data/regression/baseline_fail_report.json"
)


def load_json(path: str | Path) -> Any:
    """Load a JSON file and return its parsed contents."""
    path = Path(path)

    if not path.exists():
        return None

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def load_judge_calibration(
    path: str | Path = DEFAULT_EVALUATION_PATH,
) -> list[dict[str, Any]]:
    """Load judge calibration cases."""
    data = load_json(path)

    if not isinstance(data, list):
        return []

    return [
        item
        for item in data
        if isinstance(item, dict)
    ]


def load_regression_baseline(
    path: str | Path = DEFAULT_REGRESSION_BASELINE_PATH,
) -> dict[str, float]:
    """Load regression baseline scores."""
    data = load_json(path)

    if not isinstance(data, dict):
        return {}

    return {
        str(case_id): float(score)
        for case_id, score in data.items()
        if isinstance(score, (int, float))
    }


def load_regression_report(
    path: str | Path = DEFAULT_REGRESSION_PASS_PATH,
) -> dict[str, Any]:
    """Load a regression execution report."""
    data = load_json(path)

    if not isinstance(data, dict):
        return {}

    return data


def summarize_judge_calibration(
    cases: list[dict[str, Any]],
) -> dict[str, Any]:
    """Create dashboard-friendly judge calibration summary."""
    if not cases:
        return {
            "total_cases": 0,
            "expected_score_sum": 0.0,
            "average_expected_score": 0.0,
            "perfect_cases": 0,
            "partial_cases": 0,
            "zero_cases": 0,
        }

    scores = [
        float(case["expected_score"])
        for case in cases
        if isinstance(
            case.get("expected_score"),
            (int, float),
        )
    ]

    perfect_cases = sum(
        1
        for score in scores
        if score == 1.0
    )

    zero_cases = sum(
        1
        for score in scores
        if score == 0.0
    )

    partial_cases = sum(
        1
        for score in scores
        if 0.0 < score < 1.0
    )

    return {
        "total_cases": len(cases),
        "expected_score_sum": sum(scores),
        "average_expected_score": (
            sum(scores) / len(scores)
            if scores
            else 0.0
        ),
        "perfect_cases": perfect_cases,
        "partial_cases": partial_cases,
        "zero_cases": zero_cases,
    }


def summarize_regression_report(
    report: dict[str, Any],
) -> dict[str, Any]:
    """Create dashboard-friendly regression summary."""
    return {
        "passed": bool(report.get("passed", False)),
        "total_cases": int(report.get("total_cases", 0)),
        "passed_cases": int(report.get("passed_cases", 0)),
        "failed_cases": int(report.get("failed_cases", 0)),
        "pass_rate": float(report.get("pass_rate", 0.0)),
        "results": report.get("results", []),
        "metadata": report.get("metadata", {}),
    }