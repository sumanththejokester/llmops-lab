from __future__ import annotations

from dataclasses import asdict
from uuid import uuid4

from app.rag.citations.builder import CitationBuilder
from app.rag.context.builder import DefaultContextBuilder
from app.rag.generation.service import RAGGenerationService
from app.rag.prompting.builder import DefaultPromptBuilder
from app.rag.retrieval.models import RetrievalConfig
from app.rag.retrieval.pipeline import RetrievalRerankingPipeline
from app.rag.reranking.models import RerankingConfig
from app.rag.generation.models import RAGGenerationConfig
from app.rag_evaluation.generation_evaluator import (
    RAGGenerationEvaluator,
)
from app.rag_evaluation.models import RAGEvaluationDataset
from app.rag_evaluation.retrieval_metrics import RetrievalMetrics
from app.rag_evaluation.unified_models import (
    RAGUnifiedEvaluationResult,
    RAGUnifiedEvaluationRun,
)


class RAGUnifiedEvaluationRunner:
    """
    Execute the RAG pipeline once per evaluation case and evaluate
    both retrieval and generation quality from that single execution.
    """

    def __init__(
        self,
        retrieval_pipeline: RetrievalRerankingPipeline,
        context_builder: DefaultContextBuilder,
        citation_builder: CitationBuilder,
        prompt_builder: DefaultPromptBuilder,
        generation_service: RAGGenerationService,
        generation_evaluator: RAGGenerationEvaluator,
    ) -> None:
        if retrieval_pipeline is None:
            raise ValueError(
                "retrieval_pipeline cannot be None."
            )

        if context_builder is None:
            raise ValueError(
                "context_builder cannot be None."
            )

        if citation_builder is None:
            raise ValueError(
                "citation_builder cannot be None."
            )

        if prompt_builder is None:
            raise ValueError(
                "prompt_builder cannot be None."
            )

        if generation_service is None:
            raise ValueError(
                "generation_service cannot be None."
            )

        if generation_evaluator is None:
            raise ValueError(
                "generation_evaluator cannot be None."
            )

        self._retrieval_pipeline = retrieval_pipeline
        self._context_builder = context_builder
        self._citation_builder = citation_builder
        self._prompt_builder = prompt_builder
        self._generation_service = generation_service
        self._generation_evaluator = generation_evaluator

    def run(
        self,
        dataset: RAGEvaluationDataset,
        retrieval_config: RetrievalConfig | None = None,
        reranking_config: RerankingConfig | None = None,    
        generation_config: RAGGenerationConfig | None = None,
        checkpoint_context=None,
        cancelled=None,
    ) -> RAGUnifiedEvaluationRun:
        if not isinstance(
            dataset,
            RAGEvaluationDataset,
        ):
            raise TypeError(
                "dataset must be a RAGEvaluationDataset."
            )

        retrieval_config = (
            retrieval_config
            or RetrievalConfig()
        )

        reranking_config = (
            reranking_config
            or RerankingConfig(
                top_k=retrieval_config.top_k
            )
        )
        generation_config = (
            generation_config
            or RAGGenerationConfig()
        )

        judge = self._generation_evaluator.judge

        run = RAGUnifiedEvaluationRun(
            run_id=str(uuid4()),
            dataset_id=dataset.dataset_id,
            retrieval_strategy=(
                type(
                    self._retrieval_pipeline._retrieval_engine
                ).__name__
            ),
            k=retrieval_config.top_k,
            judge_provider=judge.provider,
            judge_model=judge.model,
        )

        for case in dataset.cases:
            if cancelled and cancelled():
                break
            identity = checkpoint_context.identity(
                dataset_id=dataset.dataset_id,
                dataset_version=dataset.version,
                case_id=case.case_id,
                generation=asdict(generation_config),
                retrieval=asdict(retrieval_config),
                reranking=asdict(reranking_config),
                judge_provider=judge.provider,
                judge_model=judge.model,
            ) if checkpoint_context else None
            if checkpoint_context and (cached := checkpoint_context.load(case.case_id, identity)) is not None:
                run.add_result(_from_checkpoint(cached))
                continue
            try:
                result = self._evaluate_case(
                    case=case,
                    retrieval_config=retrieval_config,
                    reranking_config=reranking_config,
                    generation_config=generation_config,
                )

                run.add_result(result)
                if checkpoint_context:
                    checkpoint_context.save(case.case_id, identity, result.to_dict())

            except Exception as exc:
                run.add_failure(
                    case.case_id,
                    str(exc),
                )

        return run

    def _evaluate_case(
        self,
        case,
        retrieval_config: RetrievalConfig,
        reranking_config: RerankingConfig,
        generation_config: RAGGenerationConfig,
    ) -> RAGUnifiedEvaluationResult:
        # ---------------------------------------------------------
        # 1. RETRIEVAL + RERANKING
        # ---------------------------------------------------------

        reranked_result = (
            self._retrieval_pipeline.run(
                query=case.question,
                retrieval_config=retrieval_config,
                reranking_config=reranking_config,
            )
        )

        retrieved_chunks = [
            item.chunk.chunk_id
            for item in reranked_result.chunks
        ]

        # ---------------------------------------------------------
        # 2. RETRIEVAL METRICS
        # ---------------------------------------------------------

        retrieval_metrics = RetrievalMetrics.calculate(
            retrieved_chunks=retrieved_chunks,
            relevant_chunks=case.relevant_chunks,
            k=retrieval_config.top_k,
        )

        # ---------------------------------------------------------
        # 3. BUILD CONTEXT
        # ---------------------------------------------------------

        context_result = (
            self._context_builder.build(
                reranked_result
            )
        )

        context = [
            item.content
            for item in context_result.items
        ]

        # ---------------------------------------------------------
        # 4. BUILD CITATIONS
        # ---------------------------------------------------------

        citation_result = (
            self._citation_builder.build(
                context_result
            )
        )

        # ---------------------------------------------------------
        # 5. BUILD PROMPT
        # ---------------------------------------------------------

        prompt_result = (
            self._prompt_builder.build(
                query=case.question,
                context=context_result,
            )
        )

        # ---------------------------------------------------------
        # 6. GENERATE ANSWER
        # ---------------------------------------------------------

        generation_result = (
            self._generation_service.generate(
                prompt_result,
                config=generation_config,
            )
        )

        generated_answer = generation_result.answer

        # ---------------------------------------------------------
        # 7. GENERATION EVALUATION
        # ---------------------------------------------------------

        generation_evaluation = (
            self._generation_evaluator.evaluate(
                case_id=case.case_id,
                question=case.question,
                generated_answer=generated_answer,
                context=context,
                expected_answer=case.expected_answer,
            )
        )

        if generation_evaluation.metrics is None:
            raise ValueError(
                "Generation evaluation did not produce metrics."
            )

        # ---------------------------------------------------------
        # 8. UNIFIED RESULT
        # ---------------------------------------------------------

        return RAGUnifiedEvaluationResult(
            case_id=case.case_id,
            question=case.question,
            retrieved_chunks=retrieved_chunks,
            relevant_chunks=list(
                case.relevant_chunks
            ),
            generated_answer=generated_answer,
            retrieval_metrics=retrieval_metrics,
            generation_metrics=(
                generation_evaluation.metrics
            ),
            context=context,
            metadata={
                "reranking_count": reranked_result.count,
                "context_items": context_result.count,
                "citation_count": len(
                    citation_result.citations
                ),
                "generation_provider": (
                    generation_result.provider
                ),
                "generation_model": (
                    generation_result.model
                ),
                "operational_metrics": generation_result.metadata.get(
                    "operational_metrics",
                    {},
                ),
            },
        )


def _from_checkpoint(value):
    from app.rag_evaluation.generation_models import RAGGenerationMetricResult
    from app.rag_evaluation.retrieval_metrics import RetrievalMetricResult
    return RAGUnifiedEvaluationResult(
        case_id=value["case_id"], question=value["question"],
        retrieved_chunks=value["retrieved_chunks"], relevant_chunks=value["relevant_chunks"],
        generated_answer=value["generated_answer"], context=value.get("context", []),
        retrieval_metrics=RetrievalMetricResult(**value["retrieval_metrics"]),
        generation_metrics=RAGGenerationMetricResult(**value["generation_metrics"]),
        metadata=value.get("metadata", {}),
    )
