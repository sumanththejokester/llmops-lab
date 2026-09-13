import json

from app.regression.models import (
    RegressionCaseResult,
    RegressionReport,
)
from app.regression.reporter import RegressionReportWriter


def make_report() -> RegressionReport:
    result = RegressionCaseResult(
        case_id="case-1",
        score=0.9,
        passed=True,
        baseline_score=0.85,
        score_delta=0.05,
        failure_reason=None,
        metric_scores={
            "exact_match": 1.0,
            "semantic_similarity": 0.8,
        },
        metadata={"model": "qwen3:4b"},
    )

    return RegressionReport(
        passed=True,
        results=[result],
        metadata={"dataset": "sample-v1"},
    )


def test_writer_creates_json_file(tmp_path):
    output_path = tmp_path / "regression_report.json"

    writer = RegressionReportWriter(str(output_path))
    returned_path = writer.write(make_report())

    assert returned_path == output_path
    assert output_path.exists()


def test_writer_outputs_valid_json(tmp_path):
    output_path = tmp_path / "regression_report.json"

    writer = RegressionReportWriter(str(output_path))
    writer.write(make_report())

    with output_path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    assert data["passed"] is True
    assert data["total_cases"] == 1
    assert data["passed_cases"] == 1
    assert data["failed_cases"] == 0
    assert data["pass_rate"] == 1.0


def test_writer_serializes_case_details(tmp_path):
    output_path = tmp_path / "regression_report.json"

    writer = RegressionReportWriter(str(output_path))
    writer.write(make_report())

    with output_path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    result = data["results"][0]

    assert result["case_id"] == "case-1"
    assert result["score"] == 0.9
    assert result["passed"] is True
    assert result["baseline_score"] == 0.85
    assert result["score_delta"] == 0.05
    assert result["metric_scores"]["exact_match"] == 1.0


def test_writer_creates_parent_directories(tmp_path):
    output_path = (
        tmp_path
        / "nested"
        / "reports"
        / "regression_report.json"
    )

    writer = RegressionReportWriter(str(output_path))
    writer.write(make_report())

    assert output_path.exists()
    assert output_path.parent.exists()


def test_writer_overwrites_existing_report(tmp_path):
    output_path = tmp_path / "regression_report.json"

    writer = RegressionReportWriter(str(output_path))

    first_report = make_report()
    writer.write(first_report)

    second_report = RegressionReport(
        passed=False,
        results=[],
        metadata={"dataset": "updated"},
    )
    writer.write(second_report)

    with output_path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    assert data["passed"] is False
    assert data["total_cases"] == 0
    assert data["metadata"]["dataset"] == "updated"