import argparse
import sys

from app.datasets.registry import DatasetRegistry
from app.evaluation.deterministic import (
    ContainsEvaluator,
    ExactMatchEvaluator,
    NormalizedExactMatchEvaluator,
    TokenF1Evaluator,
)
from app.evaluation.pipeline import EvaluationPipeline
from app.evaluation.runner import EvaluationRunner
from app.models.factory import build_model_gateway
from app.regression.ci import CIRegressionExecutor
from app.regression.models import (
    RegressionCase,
    RegressionConfig,
)
from app.regression.runner import RegressionRunner
from app.regression.baseline import BaselineLoader


def dataset_to_regression_cases(
    dataset,
) -> list[RegressionCase]:
    return [
        RegressionCase(
            case_id=f"{dataset.name}-{dataset.version}-{index}",
            input=example.input,
            expected_output=example.expected_output,
            metadata={
                **example.metadata,
                "tags": example.tags,
            },
        )
        for index, example in enumerate(
            dataset.examples,
            start=1,
        )
    ]

def apply_baselines(
    cases: list[RegressionCase],
    baselines: dict[str, float],
) -> list[RegressionCase]:
    return [
        RegressionCase(
            case_id=case.case_id,
            input=case.input,
            expected_output=case.expected_output,
            baseline_score=baselines.get(
                case.case_id
            ),
            metadata=case.metadata,
        )
        for case in cases
    ]

def build_regression_runner(
    minimum_score: float = 0.0,
    maximum_allowed_drop: float = 0.0,
) -> RegressionRunner:
    gateway = build_model_gateway()

    evaluation_runner = EvaluationRunner(
        evaluators=[
            ExactMatchEvaluator(),
            NormalizedExactMatchEvaluator(),
            ContainsEvaluator(),
            TokenF1Evaluator(),
        ]
    )

    pipeline = EvaluationPipeline(
        gateway=gateway,
        runner=evaluation_runner,
    )

    return RegressionRunner(
        pipeline=pipeline,
        config=RegressionConfig(
            minimum_score=minimum_score,
            maximum_allowed_drop=maximum_allowed_drop,
        ),
    )


def build_regression_executor(
    minimum_score: float = 0.0,
    maximum_allowed_drop: float = 0.0,
    report_path: str | None = None,
) -> CIRegressionExecutor:
    runner = build_regression_runner(
        minimum_score=minimum_score,
        maximum_allowed_drop=maximum_allowed_drop,
    )

    return CIRegressionExecutor(
        runner=runner,
        report_path=report_path,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run LLM regression evaluation."
    )

    parser.add_argument(
        "--dataset",
        required=True,
        help="Dataset name.",
    )

    parser.add_argument(
        "--version",
        default=None,
        help=(
            "Dataset version. "
            "Defaults to the latest version."
        ),
    )

    parser.add_argument(
        "--dataset-path",
        default="data/datasets",
        help="Dataset storage directory.",
    )

    parser.add_argument(
        "--model",
        default=None,
        help="Model name. Defaults to the configured model.",
    )

    parser.add_argument(
        "--provider",
        default=None,
        help="Model provider. Defaults to the configured provider.",
    )

    parser.add_argument(
        "--minimum-score",
        type=float,
        default=0.0,
        help="Minimum aggregate score required for the regression to pass.",
    )

    parser.add_argument(
        "--maximum-allowed-drop",
        type=float,
        default=0.0,
        help="Maximum score drop from the baseline allowed.",
    )

    parser.add_argument(
        "--report-path",
        default=None,
        help="Optional path for the JSON regression report.",
    )
    
    parser.add_argument(
        "--baseline-path",
        default=None,
        help="Optional JSON file containing baseline scores by case ID.",
    )

    return parser


def main(
    argv: list[str] | None = None,
) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    registry = DatasetRegistry(
        base_path=args.dataset_path
    )

    try:
        dataset = registry.load(
            name=args.dataset,
            version=args.version,
        )

        cases = dataset_to_regression_cases(
            dataset
        )
        
        if args.baseline_path is not None:
            baselines = BaselineLoader(
                args.baseline_path
            ).load()

            cases = apply_baselines(
                cases=cases,
                baselines=baselines,
            )

        if any(
            case.expected_output is None
            for case in cases
        ):
            raise ValueError(
                "All regression cases must have "
                "an expected_output."
            )

        executor = build_regression_executor(
            minimum_score=args.minimum_score,
            maximum_allowed_drop=args.maximum_allowed_drop,
            report_path=args.report_path,
        )

        result = executor.run(
            cases=cases,
            model=args.model,
            provider=args.provider,
        )

    except Exception as exc:
        print(
            f"Regression execution failed: {exc}",
            file=sys.stderr,
        )
        return 1

    report = result.report

    print(
        f"Dataset: {dataset.name} "
        f"v{dataset.version}"
    )
    print(
        f"Cases: {report.total_cases}"
    )
    print(
        f"Passed: {report.passed_cases}"
    )
    print(
        f"Failed: {report.failed_cases}"
    )
    print(
        f"Pass rate: {report.pass_rate:.2%}"
    )
    print(
        f"Status: {'PASSED' if report.passed else 'FAILED'}"
    )

    if result.report_path is not None:
        print(
            f"Report: {result.report_path}"
        )

    return result.exit_code


if __name__ == "__main__":
    raise SystemExit(main())