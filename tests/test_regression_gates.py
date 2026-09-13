from app.regression.gates import (
    QualityGateReport,
    QualityGateResult,
)


def test_quality_gate_result_defaults():
    gate = QualityGateResult(
        name="correctness",
        passed=True,
    )

    assert gate.name == "correctness"
    assert gate.passed is True
    assert gate.actual is None
    assert gate.threshold is None
    assert gate.message is None
    assert gate.metadata == {}


def test_quality_gate_result_stores_threshold_information():
    gate = QualityGateResult(
        name="correctness",
        passed=False,
        actual=0.72,
        threshold=0.80,
        message="Score is below threshold",
    )

    assert gate.name == "correctness"
    assert gate.passed is False
    assert gate.actual == 0.72
    assert gate.threshold == 0.80
    assert gate.message == "Score is below threshold"


def test_quality_gate_report_passes_when_all_gates_pass():
    report = QualityGateReport(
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
    )

    assert report.passed is True
    assert report.total_gates == 2
    assert report.passed_gates == 2
    assert report.failed_gates == 0


def test_quality_gate_report_fails_when_any_gate_fails():
    report = QualityGateReport(
        gates=[
            QualityGateResult(
                name="minimum_score",
                passed=True,
                actual=0.95,
                threshold=0.80,
            ),
            QualityGateResult(
                name="clarity",
                passed=False,
                actual=0.72,
                threshold=0.80,
            ),
        ]
    )

    assert report.passed is False
    assert report.total_gates == 2
    assert report.passed_gates == 1
    assert report.failed_gates == 1


def test_empty_quality_gate_report_passes():
    report = QualityGateReport()

    assert report.passed is True
    assert report.total_gates == 0
    assert report.passed_gates == 0
    assert report.failed_gates == 0


def test_quality_gate_report_to_dict():
    report = QualityGateReport(
        gates=[
            QualityGateResult(
                name="minimum_score",
                passed=True,
                actual=0.90,
                threshold=0.80,
            ),
            QualityGateResult(
                name="clarity",
                passed=False,
                actual=0.70,
                threshold=0.80,
                message="Score is below threshold",
            ),
        ]
    )

    data = report.to_dict()

    assert data["passed"] is False
    assert data["total_gates"] == 2
    assert data["passed_gates"] == 1
    assert data["failed_gates"] == 1

    assert data["gates"]["minimum_score"]["passed"] is True
    assert data["gates"]["minimum_score"]["actual"] == 0.90
    assert data["gates"]["minimum_score"]["threshold"] == 0.80

    assert data["gates"]["clarity"]["passed"] is False
    assert data["gates"]["clarity"]["actual"] == 0.70
    assert data["gates"]["clarity"]["threshold"] == 0.80
    assert (
        data["gates"]["clarity"]["message"]
        == "Score is below threshold"
    )