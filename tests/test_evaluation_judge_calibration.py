from dataclasses import dataclass

from app.evaluation.calibration.models import (
    CalibrationCase,
)
from app.evaluation.calibration.runner import (
    JudgeCalibrationRunner,
)
from app.evaluation.result import MetricResult


@dataclass
class FakeEvaluator:

    scores: dict[str, float]

    def evaluate(
        self,
        input_text: str,
        output: str,
        expected_output: str | None = None,
    ) -> MetricResult:

        score = self.scores[input_text]

        return MetricResult(
            name="llm_judge",
            score=score,
            metadata={
                "source": "fake"
            },
        )


def test_calibration_passes_within_tolerance():

    evaluator = FakeEvaluator(
        scores={
            "case-1": 0.95,
            "case-2": 0.82,
        }
    )

    runner = JudgeCalibrationRunner(
        evaluator=evaluator,
        tolerance=0.1,
    )

    cases = [
        CalibrationCase(
            case_id="case-1",
            input_text="case-1",
            output="good answer",
            expected_output="expected",
            expected_score=1.0,
        ),
        CalibrationCase(
            case_id="case-2",
            input_text="case-2",
            output="acceptable answer",
            expected_output="expected",
            expected_score=0.8,
        ),
    ]

    report = runner.run(cases)

    assert report.total_cases == 2
    assert report.passed_cases == 2
    assert report.accuracy == 1.0
    assert report.passed is True


def test_calibration_fails_outside_tolerance():

    evaluator = FakeEvaluator(
        scores={
            "case-1": 0.5,
        }
    )

    runner = JudgeCalibrationRunner(
        evaluator=evaluator,
        tolerance=0.1,
    )

    cases = [
        CalibrationCase(
            case_id="case-1",
            input_text="case-1",
            output="bad answer",
            expected_output="expected",
            expected_score=1.0,
        ),
    ]

    report = runner.run(cases)

    assert report.total_cases == 1
    assert report.passed_cases == 0
    assert report.accuracy == 0.0
    assert report.passed is False

    assert report.results[0].absolute_error == 0.5