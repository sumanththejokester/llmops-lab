from app.regression.gates import (
    QualityGateReport,
    QualityGateResult,
)
from app.regression.models import (
    RegressionCase,
    RegressionCaseResult,
    RegressionConfig,
    RegressionReport,
)
import json


def test_regression_case_defaults():
    case = RegressionCase(
        case_id="case-1",
        input="What is AI?",
    )

    assert case.case_id == "case-1"
    assert case.input == "What is AI?"
    assert case.expected_output is None
    assert case.baseline_score is None
    assert case.metadata == {}


def test_regression_config_defaults():
    config = RegressionConfig()

    assert config.minimum_score == 0.0
    assert config.maximum_allowed_drop == 0.0
    assert config.metric_thresholds == {}


def test_regression_case_result_defaults():
    result = RegressionCaseResult(
        case_id="case-1",
        score=0.95,
        passed=True,
    )

    assert result.case_id == "case-1"
    assert result.score == 0.95
    assert result.passed is True
    assert result.baseline_score is None
    assert result.score_delta is None
    assert result.failure_reason is None
    assert result.metric_scores == {}
    assert result.quality_gates is None
    assert result.metadata == {}


def test_regression_report_properties():
    report = RegressionReport(
        results=[
            RegressionCaseResult(
                case_id="case-1",
                score=0.95,
                passed=True,
            ),
            RegressionCaseResult(
                case_id="case-2",
                score=0.70,
                passed=False,
            ),
        ],
        passed=False,
    )

    assert report.total_cases == 2
    assert report.passed_cases == 1
    assert report.failed_cases == 1
    assert report.pass_rate == 0.5


def test_regression_report_empty_pass_rate():
    report = RegressionReport()

    assert report.total_cases == 0
    assert report.passed_cases == 0
    assert report.failed_cases == 0
    assert report.pass_rate == 0.0


def test_regression_case_result_to_dict():
    quality_gates = QualityGateReport(
        gates=[
            QualityGateResult(
                name="minimum_score",
                passed=True,
                actual=0.95,
                threshold=0.80,
            )
        ]
    )

    result = RegressionCaseResult(
        case_id="case-1",
        score=0.95,
        passed=True,
        baseline_score=0.90,
        score_delta=0.05,
        metric_scores={
            "correctness": 0.95,
        },
        quality_gates=quality_gates,
        metadata={
            "source": "test",
        },
    )

    data = result.to_dict()

    assert data["case_id"] == "case-1"
    assert data["score"] == 0.95
    assert data["passed"] is True
    assert data["baseline_score"] == 0.90
    assert data["score_delta"] == 0.05
    assert data["metric_scores"] == {
        "correctness": 0.95,
    }
    assert data["metadata"] == {
        "source": "test",
    }

    assert data["quality_gates"]["passed"] is True
    assert (
        data["quality_gates"]["gates"]["minimum_score"]["actual"]
        == 0.95
    )


def test_regression_case_result_to_dict_without_quality_gates():
    result = RegressionCaseResult(
        case_id="case-1",
        score=0.70,
        passed=False,
        failure_reason="Score below threshold",
    )

    data = result.to_dict()

    assert data["case_id"] == "case-1"
    assert data["score"] == 0.70
    assert data["passed"] is False
    assert (
        data["failure_reason"]
        == "Score below threshold"
    )
    assert data["quality_gates"] is None


def test_regression_report_to_dict():
    report = RegressionReport(
        results=[
            RegressionCaseResult(
                case_id="case-1",
                score=0.95,
                passed=True,
            ),
            RegressionCaseResult(
                case_id="case-2",
                score=0.70,
                passed=False,
                failure_reason="Score below threshold",
            ),
        ],
        passed=False,
        metadata={
            "model": "test-model",
            "minimum_score": 0.80,
        },
    )

    data = report.to_dict()

    assert data["passed"] is False
    assert data["total_cases"] == 2
    assert data["passed_cases"] == 1
    assert data["failed_cases"] == 1
    assert data["pass_rate"] == 0.5

    assert len(data["results"]) == 2

    assert data["results"][0]["case_id"] == "case-1"
    assert data["results"][0]["passed"] is True

    assert data["results"][1]["case_id"] == "case-2"
    assert data["results"][1]["passed"] is False
    assert (
        data["results"][1]["failure_reason"]
        == "Score below threshold"
    )

    assert data["metadata"] == {
        "model": "test-model",
        "minimum_score": 0.80,
    }
    
def test_regression_case_result_to_dict_is_json_serializable():
    quality_gates = QualityGateReport(
        gates=[
            QualityGateResult(
                name="minimum_score",
                passed=True,
                actual=0.95,
                threshold=0.80,
            ),
            QualityGateResult(
                name="correctness",
                passed=False,
                actual=0.72,
                threshold=0.90,
                message="Score is below threshold",
            ),
        ]
    )

    result = RegressionCaseResult(
        case_id="case-1",
        score=0.72,
        passed=False,
        baseline_score=0.90,
        score_delta=-0.18,
        failure_reason="Correctness below threshold",
        metric_scores={
            "correctness": 0.72,
        },
        quality_gates=quality_gates,
        metadata={
            "model": "test-model",
        },
    )

    serialized = json.dumps(result.to_dict())

    assert isinstance(serialized, str)

    parsed = json.loads(serialized)

    assert parsed["case_id"] == "case-1"
    assert parsed["score"] == 0.72
    assert parsed["passed"] is False
    assert parsed["metric_scores"]["correctness"] == 0.72
    assert (
        parsed["quality_gates"]["gates"]["correctness"]["passed"]
        is False
    )


def test_regression_report_to_dict_is_json_serializable():
    report = RegressionReport(
        results=[
            RegressionCaseResult(
                case_id="case-1",
                score=0.95,
                passed=True,
                metric_scores={
                    "correctness": 0.95,
                    "clarity": 0.90,
                },
                quality_gates=QualityGateReport(
                    gates=[
                        QualityGateResult(
                            name="minimum_score",
                            passed=True,
                            actual=0.95,
                            threshold=0.80,
                        ),
                        QualityGateResult(
                            name="correctness",
                            passed=True,
                            actual=0.95,
                            threshold=0.90,
                        ),
                    ]
                ),
            ),
            RegressionCaseResult(
                case_id="case-2",
                score=0.70,
                passed=False,
                failure_reason="Score below threshold",
                metric_scores={
                    "correctness": 0.70,
                },
                quality_gates=QualityGateReport(
                    gates=[
                        QualityGateResult(
                            name="minimum_score",
                            passed=False,
                            actual=0.70,
                            threshold=0.80,
                            message="Score below threshold",
                        ),
                    ]
                ),
            ),
        ],
        passed=False,
        metadata={
            "model": "test-model",
            "provider": "test",
        },
    )

    serialized = json.dumps(report.to_dict())

    assert isinstance(serialized, str)

    parsed = json.loads(serialized)

    assert parsed["passed"] is False
    assert parsed["total_cases"] == 2
    assert parsed["passed_cases"] == 1
    assert parsed["failed_cases"] == 1
    assert parsed["pass_rate"] == 0.5

    assert len(parsed["results"]) == 2

    assert parsed["results"][0]["passed"] is True
    assert parsed["results"][1]["passed"] is False

    assert parsed["results"][0]["quality_gates"]["passed"] is True
    assert parsed["results"][1]["quality_gates"]["passed"] is False