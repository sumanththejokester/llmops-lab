import json

from app.evaluation.logger import EvaluationLogger
from app.evaluation.record import EvaluationRecord
from app.evaluation.report import EvaluationReport
from app.evaluation.result import MetricResult


def test_evaluation_logger(tmp_path):

    log_path = (
        tmp_path
        / "evaluations"
        / "evaluations.jsonl"
    )

    logger = EvaluationLogger(
        log_path=str(log_path)
    )

    report = EvaluationReport(
        results=[
            MetricResult(
                name="exact_match",
                score=1.0,
            )
        ],
        aggregate_score=1.0,
        passed=True,
    )

    record = EvaluationRecord(
        evaluation_id="eval-1",
        run_id="run-1",
        trace_id="trace-1",
        report=report,
    )

    logger.log(record)

    assert log_path.exists()

    lines = log_path.read_text(
        encoding="utf-8"
    ).splitlines()

    assert len(lines) == 1

    data = json.loads(lines[0])

    assert data["evaluation_id"] == "eval-1"
    assert data["run_id"] == "run-1"

    assert (
        data["report"]["aggregate_score"]
        == 1.0
    )