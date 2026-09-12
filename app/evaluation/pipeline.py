from dataclasses import dataclass

from app.evaluation.record import EvaluationRecord
from app.evaluation.runner import EvaluationRunner
from app.models.gateway import ModelGateway
from app.models.result import GenerationResult


@dataclass
class PipelineResult:
    generation: GenerationResult
    evaluation: EvaluationRecord


class EvaluationPipeline:

    def __init__(
        self,
        gateway: ModelGateway,
        runner: EvaluationRunner,
    ):
        self.gateway = gateway
        self.runner = runner

    def run(
        self,
        input_text: str,
        expected_output: str | None = None,
        model: str | None = None,
        provider: str | None = None,
        dataset_id: str | None = None,
        dataset_version: str | None = None,
        threshold: float = 0.0,
        **generation_kwargs,
    ) -> PipelineResult:

        generation = self.gateway.generate(
            prompt=input_text,
            model=model,
            provider=provider,
            **generation_kwargs,
        )

        evaluation = self.runner.evaluate_and_persist(
            input_text=input_text,
            output=generation.text,
            expected_output=expected_output,
            run_id=self._get_run_id(generation),
            trace_id=self._get_trace_id(generation),
            threshold=threshold,
            dataset_id=dataset_id,
            dataset_version=dataset_version,
            model=generation.model,
            provider=generation.provider,
        )

        return PipelineResult(
            generation=generation,
            evaluation=evaluation,
        )

    @staticmethod
    def _get_run_id(
        generation: GenerationResult,
    ) -> str:
        return getattr(
            generation,
            "run_id",
            "unknown",
        )

    @staticmethod
    def _get_trace_id(
        generation: GenerationResult,
    ) -> str:
        return getattr(
            generation,
            "trace_id",
            "unknown",
        )