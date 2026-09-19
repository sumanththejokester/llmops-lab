from __future__ import annotations

from app.rag_benchmark.models import RAGBenchmarkModel
from app.rag_benchmark.pipeline import RAGBenchmarkPipeline
from app.rag_evaluation.unified_runner import (
    RAGUnifiedEvaluationRunner,
)


class RAGBenchmarkEvaluationFactory:
    """
    Create model-specific RAG evaluation runners
    using shared RAG infrastructure.
    """

    def __init__(
        self,
        pipeline: RAGBenchmarkPipeline,
    ) -> None:
        if not isinstance(
            pipeline,
            RAGBenchmarkPipeline,
        ):
            raise TypeError(
                "pipeline must be a RAGBenchmarkPipeline."
            )

        self._pipeline = pipeline

    def create(
        self,
        model: RAGBenchmarkModel,
    ) -> RAGUnifiedEvaluationRunner:
        if not isinstance(
            model,
            RAGBenchmarkModel,
        ):
            raise TypeError(
                "model must be a RAGBenchmarkModel."
            )

        return RAGUnifiedEvaluationRunner(
            retrieval_pipeline=self._pipeline.retrieval_pipeline,
            context_builder=self._pipeline.context_builder,
            citation_builder=self._pipeline.citation_builder,
            prompt_builder=self._pipeline.prompt_builder,
            generation_service=self._pipeline.generation_service,
            generation_evaluator=self._pipeline.generation_evaluator,
        )