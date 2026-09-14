import json

from app.dashboard.evaluation_data import (
    load_judge_calibration,
    load_json,
    load_regression_baseline,
    load_regression_report,
    summarize_judge_calibration,
    summarize_regression_report,
)


def test_load_json(tmp_path):
    path = tmp_path / "data.json"

    path.write_text(
        json.dumps({"value": 123}),
        encoding="utf-8",
    )

    assert load_json(path) == {"value": 123}


def test_load_json_missing_file(tmp_path):
    path = tmp_path / "missing.json"

    assert load_json(path) is None


def test_load_judge_calibration():
    cases = load_judge_calibration()

    assert len(cases) == 8
    assert cases[0]["case_id"] == "capital_correct"
    assert cases[0]["expected_score"] == 1.0


def test_load_regression_baseline():
    baseline = load_regression_baseline()

    assert baseline == {
        "regression_smoke-1.0-1": 0.30
    }


def test_load_regression_report():
    report = load_regression_report()

    assert report["passed"] is True
    assert report["total_cases"] == 1
    assert report["passed_cases"] == 1
    assert report["failed_cases"] == 0


def test_summarize_judge_calibration():
    cases = [
        {"expected_score": 1.0},
        {"expected_score": 0.0},
        {"expected_score": 0.6},
    ]

    summary = summarize_judge_calibration(cases)

    assert summary["total_cases"] == 3
    assert summary["average_expected_score"] == 0.5333333333333333
    assert summary["perfect_cases"] == 1
    assert summary["partial_cases"] == 1
    assert summary["zero_cases"] == 1


def test_summarize_empty_judge_calibration():
    summary = summarize_judge_calibration([])

    assert summary["total_cases"] == 0
    assert summary["average_expected_score"] == 0.0


def test_summarize_regression_report():
    report = {
        "passed": True,
        "total_cases": 10,
        "passed_cases": 9,
        "failed_cases": 1,
        "pass_rate": 0.9,
        "results": [],
        "metadata": {
            "model": "qwen3:4b",
        },
    }

    summary = summarize_regression_report(report)

    assert summary["passed"] is True
    assert summary["total_cases"] == 10
    assert summary["passed_cases"] == 9
    assert summary["failed_cases"] == 1
    assert summary["pass_rate"] == 0.9
    assert summary["metadata"]["model"] == "qwen3:4b"