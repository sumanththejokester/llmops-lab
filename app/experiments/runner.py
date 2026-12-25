from app.core.ids import generate_experiment_id
from app.datasets.dataset import Dataset
from app.evaluation.pipeline import EvaluationPipeline
from app.experiments.logger import PromptExperimentLogger
from app.experiments.models import (
    PromptCaseResult,
    PromptExperimentResult,
    PromptVariant,
)
from app.tracking.base import ExperimentTracker


class PromptExperimentRunner:
    def __init__(
        self,
        pipeline: EvaluationPipeline,
        experiment_logger: PromptExperimentLogger | None = None,
        experiment_tracker: ExperimentTracker | None = None,
    ):
        self.pipeline = pipeline
        self.experiment_logger = experiment_logger
        self.experiment_tracker = experiment_tracker

    def run(
        self,
        dataset: Dataset,
        prompt_variants: list[PromptVariant],
        model: str,
        provider: str = "ollama",
        threshold: float = 0.0,
        checkpoint_context=None,
        cancelled=None,
    ) -> PromptExperimentResult:

        if not prompt_variants:
            raise ValueError(
                "At least one prompt variant is required"
            )

        variant_names = [
            variant.name
            for variant in prompt_variants
        ]

        if len(variant_names) != len(set(variant_names)):
            raise ValueError(
                "Prompt variant names must be unique"
            )

        if not model.strip():
            raise ValueError(
                "Model name must not be empty"
            )

        if not provider.strip():
            raise ValueError(
                "Provider name must not be empty"
            )

        if dataset.size == 0:
            raise ValueError(
                "Dataset must contain at least one example"
            )

        experiment = None

        if self.experiment_tracker is not None:
            experiment = self.experiment_tracker.start_experiment(
                name=f"prompt-experiment-{dataset.name}",
                experiment_type="prompt",
                model=model,
                provider=provider,
                dataset_id=dataset.name,
                dataset_version=dataset.version,
            )

            self.experiment_tracker.log_parameters(
                experiment.experiment_id,
                {
                    "prompt_variant_count": len(
                        prompt_variants
                    ),
                    "case_count": dataset.size,
                    "threshold": threshold,
                },
            )

        results: list[PromptCaseResult] = []

        try:
            for variant in prompt_variants:
                for index, example in enumerate(
                    dataset.examples
                ):
                    if cancelled and cancelled():
                        break
                    case_id = (
                        example.metadata.get("case_id")
                        or f"case-{index + 1}"
                    )

                    rendered_prompt = variant.render(
                        example.input
                    )
                    checkpoint_case_id = f"{variant.name}:{case_id}"
                    identity = checkpoint_context.identity(
                        dataset=dataset.name,
                        dataset_version=dataset.version,
                        model=model,
                        provider=provider,
                        prompt_variant=variant.name,
                        prompt=rendered_prompt,
                        threshold=threshold,
                    ) if checkpoint_context else None
                    if checkpoint_context and (cached := checkpoint_context.load(checkpoint_case_id, identity)) is not None:
                        results.append(PromptCaseResult(**cached))
                        continue

                    pipeline_result = self.pipeline.run(
                        input_text=rendered_prompt,
                        expected_output=example.expected_output,
                        model=model,
                        provider=provider,
                        dataset_id=dataset.name,
                        dataset_version=dataset.version,
                        threshold=threshold,
                    )

                    generation = pipeline_result.generation
                    evaluation = pipeline_result.evaluation
                    report = evaluation.report

                    case_result = PromptCaseResult(
                            case_id=case_id,
                            prompt_variant=variant.name,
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
                        )
                    results.append(case_result)
                    if checkpoint_context:
                        checkpoint_context.save(checkpoint_case_id, identity, case_result.__dict__)

            result = PromptExperimentResult(
                experiment_id=generate_experiment_id(),
                model=model,
                provider=provider,
                prompt_variants=variant_names,
                results=results,
                metadata={
                    "dataset_id": dataset.name,
                    "dataset_version": dataset.version,
                    "prompt_variant_count": len(
                        prompt_variants
                    ),
                    "case_count": dataset.size,
                    "threshold": threshold,
                },
            )

            if self.experiment_logger is not None:
                self.experiment_logger.log(result)

            if experiment is not None:
                total = len(results)

                average_score = (
                    sum(
                        item.evaluation_score
                        for item in results
                    )
                    / total
                    if total
                    else 0.0
                )

                pass_rate = (
                    sum(
                        item.passed
                        for item in results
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

            return result

        except Exception:
            if experiment is not None:
                self.experiment_tracker.finish_experiment(
                    experiment.experiment_id,
                    status="error",
                )

            raise
