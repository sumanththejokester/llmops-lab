from app.benchmark.logger import BenchmarkLogger
from app.benchmark.models import (
    BenchmarkCaseResult,
    BenchmarkModel,
    BenchmarkResult,
)
from app.core.ids import generate_benchmark_id
from app.datasets.dataset import Dataset
from app.evaluation.pipeline import EvaluationPipeline
from app.tracking.base import ExperimentTracker
import hashlib
import json


class BenchmarkRunner:
    def __init__(
        self,
        pipeline: EvaluationPipeline,
        benchmark_logger: BenchmarkLogger | None = None,
        experiment_tracker: ExperimentTracker | None = None,
    ):
        self.pipeline = pipeline
        self.benchmark_logger = benchmark_logger
        self.experiment_tracker = experiment_tracker

    def run(
        self,
        dataset: Dataset,
        models: list[BenchmarkModel],
        threshold: float = 0.0,
        checkpoint_repository=None,
        checkpoint_job_id: str | None = None,
        checkpoint_attempt_number: int = 1,
        checkpoint_context=None,
        cancelled=None,
    ) -> BenchmarkResult:
        if not models:
            raise ValueError(
                "At least one benchmark model is required"
            )

        if dataset.size == 0:
            raise ValueError(
                "Dataset must contain at least one example"
            )

        experiment = None

        if self.experiment_tracker is not None:
            experiment = self.experiment_tracker.start_experiment(
                name=f"benchmark-{dataset.name}",
                experiment_type="benchmark",
                model=(
                    models[0].model
                    if len(models) == 1
                    else None
                ),
                provider=(
                    models[0].provider
                    if len(models) == 1
                    else None
                ),
                dataset_id=dataset.name,
                dataset_version=dataset.version,
            )

            self.experiment_tracker.log_parameters(
                experiment.experiment_id,
                {
                    "model_count": len(models),
                    "case_count": dataset.size,
                    "threshold": threshold,
                },
            )

        results: list[BenchmarkCaseResult] = []

        dataset_hash = hashlib.sha256(
            json.dumps(
                [example.__dict__ for example in dataset.examples],
                sort_keys=True,
                default=str,
            ).encode("utf-8")
        ).hexdigest()

        try:
            for benchmark_model in models:
                if cancelled and cancelled():
                    break
                for index, example in enumerate(dataset.examples):
                    if cancelled and cancelled():
                        break
                    case_id = (
                        example.metadata.get("case_id")
                        or f"case-{index + 1}"
                    )
                    checkpoint_identity = {
                        "dataset": dataset.name,
                        "dataset_version": dataset.version,
                        "dataset_hash": dataset_hash,
                        "model": benchmark_model.model,
                        "provider": benchmark_model.provider,
                        "generation_kwargs": benchmark_model.generation_kwargs,
                        "threshold": threshold,
                    }
                    if checkpoint_context is not None:
                        checkpoint_identity = checkpoint_context.identity(**checkpoint_identity)
                        cached = checkpoint_context.load(case_id, checkpoint_identity)
                    elif checkpoint_repository is not None and checkpoint_job_id:
                        cached = checkpoint_repository.get_compatible(checkpoint_job_id, "benchmark", case_id, checkpoint_identity)
                    else:
                        cached = None
                    if cached is not None:
                        results.append(BenchmarkCaseResult(**cached))
                        continue

                    try:
                        pipeline_result = self.pipeline.run(
                            input_text=example.input,
                            expected_output=example.expected_output,
                            model=benchmark_model.model,
                            provider=benchmark_model.provider,
                            dataset_id=dataset.name,
                            dataset_version=dataset.version,
                            threshold=threshold,
                            **benchmark_model.generation_kwargs,
                        )
                    except Exception as exc:
                        results.append(
                            BenchmarkCaseResult(
                                case_id=case_id,
                                model=benchmark_model.model,
                                provider=benchmark_model.provider,
                                output="",
                                evaluation_score=0.0,
                                passed=False,
                                status="error",
                                error=f"{type(exc).__name__}: {exc}",
                                metadata={
                                    "dataset_id": dataset.name,
                                    "dataset_version": dataset.version,
                                    "failure_type": type(exc).__name__,
                                },
                            )
                        )
                        continue

                    generation = pipeline_result.generation
                    evaluation = pipeline_result.evaluation
                    report = evaluation.report

                    case_result = BenchmarkCaseResult(
                            case_id=case_id,
                            model=benchmark_model.model,
                            provider=benchmark_model.provider,
                            output=generation.text,
                            evaluation_score=report.aggregate_score,
                            passed=report.passed,
                            latency_ms=generation.latency_ms,
                            prompt_tokens=generation.prompt_tokens,
                            completion_tokens=generation.completion_tokens,
                            tokens_per_second=generation.tokens_per_second,
                            evaluation_id=evaluation.evaluation_id,
                            run_id=evaluation.run_id,
                            trace_id=evaluation.trace_id,
                            metadata={
                                "dataset_id": dataset.name,
                                "dataset_version": dataset.version,
                            },
                            status="completed",
                        )
                    results.append(case_result)
                    if checkpoint_context is not None:
                        checkpoint_context.save(case_id, checkpoint_identity, case_result.__dict__)
                    elif checkpoint_repository is not None and checkpoint_job_id:
                        checkpoint_repository.put(
                            checkpoint_job_id, "benchmark", case_id,
                            checkpoint_identity, case_result.__dict__, checkpoint_attempt_number
                        )

            benchmark = BenchmarkResult(
                benchmark_id=generate_benchmark_id(),
                results=results,
                metadata={
                    "dataset_id": dataset.name,
                    "dataset_version": dataset.version,
                    "dataset_hash": dataset_hash,
                    "model_count": len(models),
                    "case_count": dataset.size,
                    "threshold": threshold,
                },
            )

            if self.benchmark_logger is not None:
                self.benchmark_logger.log(benchmark)

            if experiment is not None:
                total = len(results)

                average_score = (
                    sum(
                        result.evaluation_score
                        for result in results
                    )
                    / total
                    if total
                    else 0.0
                )

                pass_rate = (
                    sum(
                        result.passed
                        for result in results
                    )
                    / total
                    if total
                    else 0.0
                )

                self.experiment_tracker.log_metrics(
                    experiment.experiment_id,
                    {
                        "average_score": average_score,
                        "pass_rate": pass_rate,
                    },
                )

                self.experiment_tracker.finish_experiment(
                    experiment.experiment_id,
                    status="success",
                )

            return benchmark

        except Exception:
            if experiment is not None:
                self.experiment_tracker.finish_experiment(
                    experiment.experiment_id,
                    status="error",
                )

            raise
