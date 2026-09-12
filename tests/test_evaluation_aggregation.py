import pytest

from app.evaluation.aggregation import aggregate_results
from app.evaluation.report import EvaluationReport
from app.evaluation.result import MetricResult


def test_aggregate_results():
    results = [
        MetricResult(
            name="exact_match",
            score=1.0,
        ),
        MetricResult(
            name="token_f1",
            score=0.8,
        ),
    ]

    report = aggregate_results(
        results
    )

    assert isinstance(
        report,
        EvaluationReport,
    )

    assert report.aggregate_score == pytest.approx(
        0.9
    )

    assert report.passed is True


def test_aggregate_results_fails_threshold():
    results = [
        MetricResult(
            name="exact_match",
            score=1.0,
        ),
        MetricResult(
            name="token_f1",
            score=0.4,
        ),
    ]

    report = aggregate_results(
        results,
        threshold=0.5,
    )

    assert report.aggregate_score == pytest.approx(
        0.7
    )

    assert report.passed is False


def test_aggregate_results_empty():
    report = aggregate_results([])

    assert report.aggregate_score == 0.0
    assert report.passed is False


def test_report_scores():
    results = [
        MetricResult(
            name="exact_match",
            score=1.0,
        ),
        MetricResult(
            name="token_f1",
            score=0.8,
        ),
    ]

    report = EvaluationReport(
        results=results,
        aggregate_score=0.9,
        passed=True,
    )

    assert report.scores == {
        "exact_match": 1.0,
        "token_f1": 0.8,
    }