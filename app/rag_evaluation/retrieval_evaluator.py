from __future__ import annotations

from dataclasses import dataclass

from app.rag.retrieval.base import RetrievalEngine
from app.rag.retrieval.models import RetrievalConfig
from app.rag_evaluation.models import RAGEvaluationCase
from app.rag_evaluation.retrieval_metrics import (
    RetrievalMetricResult,
    RetrievalMetrics,
)


@dataclass(frozen=True)
class RAGEvaluationRetrievalResult:
    case_id: str
    question: str
    retrieved_chunks: list[str]
    relevant_chunks: list[str]
    metrics: RetrievalMetricResult


class RAGRetrievalEvaluator:
    """Evaluate the retrieval stage of a RAG pipeline."""

    def __init__(
        self,
        retrieval_engine: RetrievalEngine,
    ) -> None:
        if retrieval_engine is None:
            raise ValueError(
                "retrieval_engine cannot be None."
            )

        self.retrieval_engine = retrieval_engine

    def evaluate_case(
        self,
        case: RAGEvaluationCase,
        k: int = 5,
    ) -> RAGEvaluationRetrievalResult:
        if not isinstance(case, RAGEvaluationCase):
            raise TypeError(
                "case must be a RAGEvaluationCase."
            )

        if k <= 0:
            raise ValueError(
                "k must be greater than zero."
            )

        retrieval_config = RetrievalConfig(
            top_k=k,
        )

        retrieval_result = self.retrieval_engine.retrieve(
            case.question,
            retrieval_config,
        )

        retrieved_chunks = [
            chunk.chunk_id
            for chunk in retrieval_result.chunks
        ]

        metrics = RetrievalMetrics.calculate(
            retrieved_chunks=retrieved_chunks,
            relevant_chunks=case.relevant_chunks,
            k=k,
        )

        return RAGEvaluationRetrievalResult(
            case_id=case.case_id,
            question=case.question,
            retrieved_chunks=retrieved_chunks,
            relevant_chunks=list(case.relevant_chunks),
            metrics=metrics,
        )