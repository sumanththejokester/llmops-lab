from datetime import datetime, timezone

from app.evaluation.record import EvaluationRecord
from app.evaluation.report import EvaluationReport
from app.evaluation.result import MetricResult


def test_evaluation_record_to_dict():

    report = EvaluationReport(
        results=[
            MetricResult(
                name="exact_match",
                score=1.0,
            ),
            MetricResult(
                name="semantic_similarity",
                score=0.9,
            ),
        ],
        aggregate_score=0.95,
        passed=True,
    )

    record = EvaluationRecord(
        evaluation_id="eval-1",
        run_id="run-1",
        trace_id="trace-1",
        created_at=datetime(
            2026,
            9,
            13,
            tzinfo=timezone.utc,
        ),
        dataset_id="qa-dataset",
        dataset_version="1.0.0",
        model="qwen3:4b",
        provider="ollama",
        report=report,
    )

    data = record.to_dict()

    assert data["evaluation_id"] == "eval-1"
    assert data["run_id"] == "run-1"
    assert data["trace_id"] == "trace-1"

    assert data["dataset_id"] == "qa-dataset"
    assert data["dataset_version"] == "1.0.0"

    assert data["model"] == "qwen3:4b"
    assert data["provider"] == "ollama"

    assert data["report"]["aggregate_score"] == 0.95
    assert data["report"]["passed"] is True

    assert len(data["report"]["results"]) == 2

    assert (
        data["report"]["results"][0]["name"]
        == "exact_match"
    )

    assert (
        data["report"]["results"][1]["score"]
        == 0.9
    )