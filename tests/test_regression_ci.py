import json

from app.regression.ci import (
    CIRegressionExecutor,
    CIRegressionResult,
)
from app.regression.models import (
    RegressionCase,
    RegressionCaseResult,
    RegressionReport,
)


class FakeRegressionRunner:
    def __init__(self, report):
        self.report = report
        self.calls = []

    def run(self, cases, model=None, provider=None, **generation_kwargs):
        self.calls.append(
            {
                "cases": cases,
                "model": model,
                "provider": provider,
                "generation_kwargs": generation_kwargs,
            }
        )
        return self.report


def make_passing_report():
    return RegressionReport(
        results=[
            RegressionCaseResult(
                case_id="case-1",
                score=0.95,
                passed=True,
            )
        ],
        passed=True,
    )


def make_failing_report():
    return RegressionReport(
        results=[
            RegressionCaseResult(
                case_id="case-1",
                score=0.45,
                passed=False,
                failure_reason="Score below threshold",
            )
        ],
        passed=False,
    )


def test_ci_result_returns_zero_for_passing_report():
    result = CIRegressionResult(
        report=make_passing_report()
    )

    assert result.exit_code == 0


def test_ci_result_returns_nonzero_for_failing_report():
    result = CIRegressionResult(
        report=make_failing_report()
    )

    assert result.exit_code == 1


def test_executor_runs_regression_runner():
    report = make_passing_report()
    runner = FakeRegressionRunner(report)

    cases = [
        RegressionCase(
            case_id="case-1",
            input="What is 2 + 2?",
            expected_output="4",
        )
    ]

    executor = CIRegressionExecutor(runner)

    result = executor.run(
        cases=cases,
        model="qwen3:4b",
        provider="ollama",
        temperature=0,
    )

    assert result.report is report
    assert result.exit_code == 0

    assert len(runner.calls) == 1
    assert runner.calls[0]["cases"] == cases
    assert runner.calls[0]["model"] == "qwen3:4b"
    assert runner.calls[0]["provider"] == "ollama"
    assert runner.calls[0]["generation_kwargs"]["temperature"] == 0


def test_executor_writes_report_when_path_is_configured(tmp_path):
    report = make_passing_report()
    runner = FakeRegressionRunner(report)

    output_path = (
        tmp_path / "reports" / "regression.json"
    )

    executor = CIRegressionExecutor(
        runner,
        report_path=str(output_path),
    )

    result = executor.run(cases=[])

    assert result.report_path == output_path
    assert output_path.exists()

    with output_path.open(
        "r",
        encoding="utf-8",
    ) as file:
        data = json.load(file)

    assert data["passed"] is True
    assert data["total_cases"] == 1


def test_executor_does_not_write_report_without_path(tmp_path):
    report = make_passing_report()
    runner = FakeRegressionRunner(report)

    executor = CIRegressionExecutor(runner)

    result = executor.run(cases=[])

    assert result.report_path is None

    expected_path = tmp_path / "regression.json"
    assert not expected_path.exists()


def test_failing_report_produces_ci_failure():
    report = make_failing_report()
    runner = FakeRegressionRunner(report)

    executor = CIRegressionExecutor(runner)

    result = executor.run(cases=[])

    assert result.report.passed is False
    assert result.exit_code == 1