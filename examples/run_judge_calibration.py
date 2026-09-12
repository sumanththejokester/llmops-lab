from app.evaluation.calibration.loader import (
    load_calibration_cases,
)
from app.evaluation.calibration.runner import (
    JudgeCalibrationRunner,
)
from app.evaluation.judge.config import (
    JudgeConfig,
)
from app.evaluation.judge.evaluator import (
    LLMJudgeEvaluator,
)
from app.models.gateway import ModelGateway


CALIBRATION_DATASET = (
    "data/evaluation/judge_calibration.json"
)


def main():

    cases = load_calibration_cases(
        CALIBRATION_DATASET
    )

    gateway = ModelGateway()

    evaluator = LLMJudgeEvaluator(
        gateway=gateway,
        model="qwen3:4b",
        provider="ollama",
        config=JudgeConfig(
            temperature=0.0,
            num_predict=512,
            think=False,
        ),
    )

    runner = JudgeCalibrationRunner(
        evaluator=evaluator,
        tolerance=0.20,
    )

    report = runner.run(cases)

    print()
    print("=" * 70)
    print("LLM JUDGE CALIBRATION")
    print("=" * 70)

    print()

    for result in report.results:

        print(
            f"{result.case_id}: "
            f"expected={result.expected_score:.2f}, "
            f"actual={result.actual_score:.2f}, "
            f"error={result.absolute_error:.2f}, "
            f"passed={result.passed}"
        )

    print()

    print(
        "Total cases:",
        report.total_cases,
    )

    print(
        "Passed cases:",
        report.passed_cases,
    )

    print(
        "Accuracy:",
        f"{report.accuracy:.2%}",
    )

    print(
        "Mean absolute error:",
        f"{report.mean_absolute_error:.4f}",
    )

    print(
        "Calibration passed:",
        report.passed,
    )

    print("=" * 70)


if __name__ == "__main__":
    main()