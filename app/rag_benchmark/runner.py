from __future__ import annotations

from uuid import uuid4

from app.rag_benchmark.models import (
    RAGBenchmarkModel,
    RAGBenchmarkModelResult,
    RAGBenchmarkRun,
)
from app.rag_evaluation.models import RAGEvaluationDataset
from app.rag.generation.models import RAGGenerationConfig
from app.tracking.base import ExperimentTracker

class RAGBenchmarkRunner:
    """
    Execute the same RAG evaluation dataset across
    multiple configured models.
    """

    def __init__(
        self,
        evaluation_runner_factory,
        experiment_tracker: ExperimentTracker | None = None,
    ) -> None:
        if evaluation_runner_factory is None:
            raise ValueError(
                "evaluation_runner_factory cannot be None."
            )

        if not callable(evaluation_runner_factory):
            raise TypeError(
                "evaluation_runner_factory must be callable."
            )

        self._evaluation_runner_factory = (
            evaluation_runner_factory
        )
        self._experiment_tracker = experiment_tracker

    def run(
        self,
        dataset: RAGEvaluationDataset,
        models: list[RAGBenchmarkModel],
        checkpoint_context=None,
        cancelled=None,
    ) -> RAGBenchmarkRun:
        if not isinstance(
            dataset,
            RAGEvaluationDataset,
        ):
            raise TypeError(
                "dataset must be a RAGEvaluationDataset."
            )

        if not isinstance(models, list):
            raise TypeError(
                "models must be a list."
            )

        if not models:
            raise ValueError(
                "models cannot be empty."
            )

        for model in models:
            if not isinstance(
                model,
                RAGBenchmarkModel,
            ):
                raise TypeError(
                    "models must contain only "
                    "RAGBenchmarkModel instances."
                )
        experiment = None

        if self._experiment_tracker is not None:
            experiment = self._experiment_tracker.start_experiment(
                name=f"rag-benchmark-{dataset.name}",
                experiment_type="rag_benchmark",
                dataset_id=dataset.dataset_id,
                dataset_version=dataset.version,
            )

            self._experiment_tracker.log_parameters(
                experiment.experiment_id,
                {
                    "model_count": len(models),
                    "case_count": dataset.size,
                    "models": [
                        f"{model.provider}/{model.model}"
                        for model in models
                    ],
                },
            )
        benchmark_run = RAGBenchmarkRun(
            benchmark_id=str(uuid4()),
            dataset_id=dataset.dataset_id,
        )

        try:
            for model in models:
                if cancelled and cancelled():
                    break
                try:
                    result = self._run_model(
                        dataset=dataset,
                        model=model,
                        checkpoint_context=checkpoint_context,
                        cancelled=cancelled,
                    )
    
                    benchmark_run.add_result(
                        result
                    )
    
                except Exception as exc:
                    benchmark_run.add_result(
                        RAGBenchmarkModelResult(
                            provider=model.provider,
                            model=model.model,
                            evaluated_cases=0,
                            failed_cases=dataset.size,
                            failures=[
                                {
                                    "case_id": "__benchmark__",
                                    "error": str(exc),
                                }
                            ],
                        )
                    )
            if experiment is not None:
                summary = benchmark_run.summary()

                model_results = summary.model_results

                def average_metric(
                    metric_group: str,
                    metric_name: str,
                ) -> float:
                    values = [
                        getattr(result, metric_group).get(metric_name)
                        for result in model_results
                    ]

                    values = [
                        float(value)
                        for value in values
                        if value is not None
                    ]

                    if not values:
                        return 0.0

                    return sum(values) / len(values)

                self._experiment_tracker.log_metrics(
                    experiment.experiment_id,
                    {
                        "recall_at_k": average_metric(
                            "retrieval_metrics",
                            "recall_at_k",
                        ),
                        "precision_at_k": average_metric(
                            "retrieval_metrics",
                            "precision_at_k",
                        ),
                        "reciprocal_rank": average_metric(
                            "retrieval_metrics",
                            "reciprocal_rank",
                        ),
                        "answer_relevance": average_metric(
                            "generation_metrics",
                            "answer_relevance",
                        ),
                        "faithfulness": average_metric(
                            "generation_metrics",
                            "faithfulness",
                        ),
                        "correctness": average_metric(
                            "generation_metrics",
                            "correctness",
                        ),
                    },
                )
                
                self._experiment_tracker.finish_experiment(
                    experiment.experiment_id,
                    status="success",
                )
        except Exception:
            if experiment is not None:
                self._experiment_tracker.finish_experiment(
                    experiment.experiment_id,
                    status="error",
                )
            raise
            
        return benchmark_run

    def _run_model(
        self,
        dataset: RAGEvaluationDataset,
        model: RAGBenchmarkModel,
        checkpoint_context=None,
        cancelled=None,
    ) -> RAGBenchmarkModelResult:
        evaluation_runner = (
            self._evaluation_runner_factory(model)
        )

        if evaluation_runner is None:
            raise ValueError(
                "evaluation_runner_factory returned None."
            )

        generation_config = RAGGenerationConfig(
            provider=model.provider,
            model=model.model,
            temperature=0.2,
            max_tokens=500,
            think=False,
        )

        run_kwargs = {"generation_config": generation_config}
        if checkpoint_context is not None:
            run_kwargs["checkpoint_context"] = checkpoint_context
        if cancelled is not None:
            run_kwargs["cancelled"] = cancelled
        evaluation_run = evaluation_runner.run(dataset, **run_kwargs)

        summary = evaluation_run.summary()
        
        operational_metrics = self._calculate_operational_metrics(
            evaluation_run
        )

        return RAGBenchmarkModelResult(
            provider=model.provider,
            model=model.model,
            retrieval_metrics={
                "recall_at_k": summary.recall_at_k,
                "precision_at_k": summary.precision_at_k,
                "reciprocal_rank": summary.reciprocal_rank,
            },
            generation_metrics={
                "answer_relevance": summary.answer_relevance,
                "faithfulness": summary.faithfulness,
                "correctness": summary.correctness,
            },
            operational_metrics=operational_metrics,
            evaluated_cases=summary.evaluated_cases,
            failed_cases=summary.failed_cases,
            failures=list(
                evaluation_run.failures
            ),
            metadata={
                "retrieval_strategy": (
                    evaluation_run.retrieval_strategy
                ),
                "k": evaluation_run.k,
                "judge_provider": (
                    evaluation_run.judge_provider
                ),
                "judge_model": (
                    evaluation_run.judge_model
                ),
                **model.metadata,
            },
        )
        
    def _calculate_operational_metrics(
        self,
        evaluation_run,
    ) -> dict[str, float]:
        results = evaluation_run.results

        if not results:
            return {}

        operational_values = [
            result.metadata.get(
                "operational_metrics",
                {},
            )
            for result in results
        ]

        operational_values = [
            values
            for values in operational_values
            if values
        ]

        if not operational_values:
            return {}

        def average(key: str) -> float:
            values = [
                float(metrics[key])
                for metrics in operational_values
                if key in metrics
                and metrics[key] is not None
            ]

            if not values:
                return 0.0

            return sum(values) / len(values)

        return {
            "latency_ms": average("latency_ms"),
            "prompt_tokens": average("prompt_tokens"),
            "completion_tokens": average("completion_tokens"),
            "total_tokens": average("total_tokens"),
            "tokens_per_second": average("tokens_per_second"),
        }
