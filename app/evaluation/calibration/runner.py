from dataclasses import dataclass, field

from app.evaluation.calibration.models import (
    CalibrationCase,
    CalibrationResult,
)
from app.evaluation.judge.evaluator import (
    LLMJudgeEvaluator,
)


@dataclass
class CalibrationReport:
    results: list[CalibrationResult] = field(
        default_factory=list
    )

    mean_absolute_error: float = 0.0

    passed: bool = False

    @property
    def total_cases(self) -> int:
        return len(self.results)

    @property
    def passed_cases(self) -> int:
        return sum(
            result.passed
            for result in self.results
        )

    @property
    def accuracy(self) -> float:
        if not self.results:
            return 0.0

        return self.passed_cases / len(self.results)


class JudgeCalibrationRunner:

    def __init__(
        self,
        evaluator: LLMJudgeEvaluator,
        tolerance: float = 0.1,
    ):
        if tolerance < 0:
            raise ValueError(
                "tolerance must be >= 0"
            )

        self.evaluator = evaluator
        self.tolerance = tolerance

    def run(
        self,
        cases: list[CalibrationCase],
        checkpoint_context=None,
        cancelled=None,
    ) -> CalibrationReport:

        results: list[CalibrationResult] = []

        for case in cases:
            if cancelled and cancelled():
                break
            identity = checkpoint_context.identity(
                case_id=case.case_id,
                expected_score=case.expected_score,
                input_text=case.input_text,
                output=case.output,
            ) if checkpoint_context else None
            if checkpoint_context and (cached := checkpoint_context.load(case.case_id, identity)) is not None:
                results.append(CalibrationResult(**cached))
                continue
            metric_result = self.evaluator.evaluate(
                input_text=case.input_text,
                output=case.output,
                expected_output=case.expected_output,
            )

            actual_score = metric_result.score

            absolute_error = abs(
                case.expected_score - actual_score
            )

            passed = (
                absolute_error
                <= self.tolerance
            )

            case_result = CalibrationResult(
                    case_id=case.case_id,
                    expected_score=case.expected_score,
                    actual_score=actual_score,
                    absolute_error=absolute_error,
                    passed=passed,
                    metadata=metric_result.metadata,
                )
            results.append(case_result)
            if checkpoint_context:
                checkpoint_context.save(case.case_id, identity, case_result.__dict__)

        mean_absolute_error = (
            sum(
                result.absolute_error
                for result in results
            )
            / len(results)
            if results
            else 0.0
        )

        passed = all(
            result.passed
            for result in results
        ) if results else False

        return CalibrationReport(
            results=results,
            mean_absolute_error=mean_absolute_error,
            passed=passed,
        )
