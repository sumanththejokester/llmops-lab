from unittest.mock import Mock

import pytest

from app.evaluation.pipeline import PipelineResult
from app.evaluation.record import EvaluationRecord
from app.evaluation.report import EvaluationReport
from app.evaluation.result import MetricResult
from app.models.result import GenerationResult
from app.regression.models import RegressionCase, RegressionConfig
from app.regression.runner import RegressionRunner


def make_pipeline(
    score: float,
    metric_scores: dict[str, float] | None = None,
):
    pipeline = Mock()

    if metric_scores is None:
        metric_scores = {}

    metric_results = [
        MetricResult(
            name=name,
            score=metric_score,
        )
        for name, metric_score in metric_scores.items()
    ]

    pipeline.run.return_value = PipelineResult(
        generation=GenerationResult(
            text="expected",
            model="test-model",
            provider="test",
            latency_ms=10.0,
        ),
        evaluation=EvaluationRecord(
            evaluation_id="eval-1",
            run_id="run-1",
            trace_id="trace-1",
            model="test-model",
            provider="test",
            report=EvaluationReport(
                aggregate_score=score,
                passed=True,
                results=metric_results,
            ),
        ),
    )

    return pipeline


def test_regression_passes_when_score_meets_threshold():
    runner = RegressionRunner(
        pipeline=make_pipeline(0.95),
        config=RegressionConfig(
            minimum_score=0.80,
        ),
    )

    report = runner.run(
        cases=[
            RegressionCase(
                case_id="case-1",
                input="test",
                expected_output="expected",
            )
        ]
    )

    assert report.passed is True
    assert report.total_cases == 1
    assert report.passed_cases == 1
    assert report.failed_cases == 0

    result = report.results[0]

    assert result.case_id == "case-1"
    assert result.score == 0.95
    assert result.passed is True
    assert result.failure_reason is None


def test_regression_fails_below_minimum_score():
    runner = RegressionRunner(
        pipeline=make_pipeline(0.70),
        config=RegressionConfig(
            minimum_score=0.80,
        ),
    )

    report = runner.run(
        cases=[
            RegressionCase(
                case_id="case-1",
                input="test",
                expected_output="expected",
            )
        ]
    )

    assert report.passed is False
    assert report.total_cases == 1
    assert report.passed_cases == 0
    assert report.failed_cases == 1

    result = report.results[0]

    assert result.score == 0.70
    assert result.passed is False
    assert "below minimum threshold" in result.failure_reason


def test_regression_passes_with_acceptable_drop():
    runner = RegressionRunner(
        pipeline=make_pipeline(0.90),
        config=RegressionConfig(
            maximum_allowed_drop=0.10,
        ),
    )

    report = runner.run(
        cases=[
            RegressionCase(
                case_id="case-1",
                input="test",
                expected_output="expected",
                baseline_score=1.00,
            )
        ]
    )

    assert report.passed is True

    result = report.results[0]

    assert result.score == 0.90
    assert result.baseline_score == 1.00
    assert result.score_delta == pytest.approx(-0.10)
    assert result.passed is True
    assert result.failure_reason is None


def test_regression_fails_when_drop_exceeds_limit():
    runner = RegressionRunner(
        pipeline=make_pipeline(0.70),
        config=RegressionConfig(
            maximum_allowed_drop=0.10,
        ),
    )

    report = runner.run(
        cases=[
            RegressionCase(
                case_id="case-1",
                input="test",
                expected_output="expected",
                baseline_score=0.90,
            )
        ]
    )

    assert report.passed is False

    result = report.results[0]

    assert result.score == 0.70
    assert result.baseline_score == 0.90
    assert result.score_delta == pytest.approx(-0.20)
    assert result.passed is False
    assert "exceeding allowed drop" in result.failure_reason


def test_regression_without_baseline_uses_threshold():
    runner = RegressionRunner(
        pipeline=make_pipeline(0.85),
        config=RegressionConfig(
            minimum_score=0.80,
            maximum_allowed_drop=0.05,
        ),
    )

    report = runner.run(
        cases=[
            RegressionCase(
                case_id="case-1",
                input="test",
                expected_output="expected",
            )
        ]
    )

    assert report.passed is True

    result = report.results[0]

    assert result.score == 0.85
    assert result.baseline_score is None
    assert result.score_delta is None
    assert result.passed is True


def test_metric_thresholds_pass():
    runner = RegressionRunner(
        pipeline=make_pipeline(
            score=0.90,
            metric_scores={
                "correctness": 0.95,
                "relevance": 0.90,
                "clarity": 0.85,
            },
        ),
        config=RegressionConfig(
            minimum_score=0.80,
            metric_thresholds={
                "correctness": 0.90,
                "relevance": 0.85,
                "clarity": 0.80,
            },
        ),
    )

    report = runner.run(
        cases=[
            RegressionCase(
                case_id="case-1",
                input="test",
                expected_output="expected",
            )
        ]
    )

    assert report.passed is True

    result = report.results[0]

    assert result.metric_scores == {
        "correctness": 0.95,
        "relevance": 0.90,
        "clarity": 0.85,
    }


def test_metric_threshold_failure():
    runner = RegressionRunner(
        pipeline=make_pipeline(
            score=0.90,
            metric_scores={
                "correctness": 0.95,
                "relevance": 0.90,
                "clarity": 0.70,
            },
        ),
        config=RegressionConfig(
            minimum_score=0.80,
            metric_thresholds={
                "correctness": 0.90,
                "relevance": 0.85,
                "clarity": 0.80,
            },
        ),
    )

    report = runner.run(
        cases=[
            RegressionCase(
                case_id="case-1",
                input="test",
                expected_output="expected",
            )
        ]
    )

    assert report.passed is False

    result = report.results[0]

    assert result.passed is False
    assert "clarity" in result.failure_reason
    assert "below minimum threshold" in result.failure_reason


def test_missing_metric_fails_regression():
    runner = RegressionRunner(
        pipeline=make_pipeline(
            score=0.95,
            metric_scores={
                "correctness": 0.95,
                "relevance": 0.90,
            },
        ),
        config=RegressionConfig(
            minimum_score=0.80,
            metric_thresholds={
                "correctness": 0.90,
                "faithfulness": 0.85,
            },
        ),
    )

    report = runner.run(
        cases=[
            RegressionCase(
                case_id="case-1",
                input="test",
                expected_output="expected",
            )
        ]
    )

    assert report.passed is False

    result = report.results[0]

    assert "faithfulness" in result.failure_reason
    assert "not found" in result.failure_reason


def test_empty_cases_raise_error():
    runner = RegressionRunner(
        pipeline=make_pipeline(1.0)
    )

    with pytest.raises(ValueError, match="At least one regression case"):
        runner.run(cases=[])


@pytest.mark.parametrize(
    "config",
    [
        RegressionConfig(
            minimum_score=-0.1
        ),
        RegressionConfig(
            minimum_score=1.1
        ),
        RegressionConfig(
            maximum_allowed_drop=-0.1
        ),
        RegressionConfig(
            maximum_allowed_drop=1.1
        ),
        RegressionConfig(
            metric_thresholds={
                "correctness": -0.1
            }
        ),
        RegressionConfig(
            metric_thresholds={
                "correctness": 1.1
            }
        ),
        RegressionConfig(
            metric_thresholds={
                "": 0.8
            }
        ),
    ],
)
def test_invalid_config_raises(config):
    with pytest.raises(ValueError):
        RegressionRunner(
            pipeline=make_pipeline(1.0),
            config=config,
        )
        
def test_regression_result_contains_quality_gate_report():
    runner = RegressionRunner(
        pipeline=make_pipeline(
            score=0.92,
            metric_scores={
                "correctness": 0.95,
                "relevance": 0.90,
            },
        ),
        config=RegressionConfig(
            minimum_score=0.80,
            metric_thresholds={
                "correctness": 0.90,
                "relevance": 0.85,
            },
        ),
    )

    report = runner.run(
        cases=[
            RegressionCase(
                case_id="case-1",
                input="test",
                expected_output="expected",
            )
        ]
    )

    result = report.results[0]

    assert result.quality_gates is not None
    assert result.quality_gates.passed is True
    assert result.quality_gates.total_gates == 3
    assert result.quality_gates.passed_gates == 3
    assert result.quality_gates.failed_gates == 0


def test_quality_gate_report_contains_minimum_score_gate():
    runner = RegressionRunner(
        pipeline=make_pipeline(score=0.75),
        config=RegressionConfig(
            minimum_score=0.80,
        ),
    )

    report = runner.run(
        cases=[
            RegressionCase(
                case_id="case-1",
                input="test",
                expected_output="expected",
            )
        ]
    )

    quality_gates = report.results[0].quality_gates

    assert quality_gates is not None

    gate = quality_gates.gates[0]

    assert gate.name == "minimum_score"
    assert gate.passed is False
    assert gate.actual == 0.75
    assert gate.threshold == 0.80
    assert gate.message is not None


def test_quality_gate_report_contains_baseline_drop_gate():
    runner = RegressionRunner(
        pipeline=make_pipeline(score=0.75),
        config=RegressionConfig(
            maximum_allowed_drop=0.10,
        ),
    )

    report = runner.run(
        cases=[
            RegressionCase(
                case_id="case-1",
                input="test",
                expected_output="expected",
                baseline_score=0.90,
            )
        ]
    )

    quality_gates = report.results[0].quality_gates

    assert quality_gates is not None
    assert quality_gates.total_gates == 2

    gate = quality_gates.gates[1]

    assert gate.name == "maximum_allowed_drop"
    assert gate.passed is False
    assert gate.actual == pytest.approx(0.15)
    assert gate.threshold == 0.10
    assert gate.message is not None


def test_quality_gate_report_contains_metric_gates():
    runner = RegressionRunner(
        pipeline=make_pipeline(
            score=0.90,
            metric_scores={
                "correctness": 0.95,
                "clarity": 0.70,
            },
        ),
        config=RegressionConfig(
            minimum_score=0.80,
            metric_thresholds={
                "correctness": 0.90,
                "clarity": 0.80,
            },
        ),
    )

    report = runner.run(
        cases=[
            RegressionCase(
                case_id="case-1",
                input="test",
                expected_output="expected",
            )
        ]
    )

    quality_gates = report.results[0].quality_gates

    assert quality_gates is not None
    assert quality_gates.total_gates == 3

    gates_by_name = {
        gate.name: gate
        for gate in quality_gates.gates
    }

    assert gates_by_name["minimum_score"].passed is True

    assert gates_by_name["correctness"].passed is True
    assert gates_by_name["correctness"].actual == 0.95
    assert gates_by_name["correctness"].threshold == 0.90

    assert gates_by_name["clarity"].passed is False
    assert gates_by_name["clarity"].actual == 0.70
    assert gates_by_name["clarity"].threshold == 0.80


def test_multiple_gate_failures_are_preserved():
    runner = RegressionRunner(
        pipeline=make_pipeline(
            score=0.70,
            metric_scores={
                "correctness": 0.60,
                "clarity": 0.65,
            },
        ),
        config=RegressionConfig(
            minimum_score=0.80,
            metric_thresholds={
                "correctness": 0.90,
                "clarity": 0.80,
            },
        ),
    )

    report = runner.run(
        cases=[
            RegressionCase(
                case_id="case-1",
                input="test",
                expected_output="expected",
            )
        ]
    )

    result = report.results[0]

    assert result.passed is False
    assert result.quality_gates is not None

    assert result.quality_gates.total_gates == 3
    assert result.quality_gates.failed_gates == 3

    assert len(
        [
            gate
            for gate in result.quality_gates.gates
            if not gate.passed
        ]
    ) == 3

    assert result.failure_reason is not None
    assert "minimum threshold" in result.failure_reason
    assert "correctness" in result.failure_reason
    assert "clarity" in result.failure_reason