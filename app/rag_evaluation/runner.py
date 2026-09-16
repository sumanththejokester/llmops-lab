from __future__ import annotations

from uuid import uuid4

from app.rag.retrieval.base import RetrievalEngine
from app.rag_evaluation.models import RAGEvaluationDataset
from app.rag_evaluation.retrieval_evaluator import (
    RAGRetrievalEvaluator,
)
from app.rag_evaluation.run_models import RAGEvaluationRun


class RAGEvaluationRunner:
    """Run retrieval evaluation across an entire dataset."""

    def __init__(
        self,
        retrieval_engine: RetrievalEngine,
    ) -> None:
        if retrieval_engine is None:
            raise ValueError(
                "retrieval_engine cannot be None."
            )

        self.retrieval_engine = retrieval_engine
        self.evaluator = RAGRetrievalEvaluator(
            retrieval_engine=retrieval_engine,
        )

    def run(
        self,
        dataset: RAGEvaluationDataset,
        retrieval_strategy: str,
        k: int = 5,
    ) -> RAGEvaluationRun:
        if not isinstance(
            dataset,
            RAGEvaluationDataset,
        ):
            raise TypeError(
                "dataset must be a RAGEvaluationDataset."
            )

        if not retrieval_strategy.strip():
            raise ValueError(
                "retrieval_strategy cannot be empty."
            )

        if k <= 0:
            raise ValueError(
                "k must be greater than zero."
            )

        run = RAGEvaluationRun(
            run_id=str(uuid4()),
            dataset_id=dataset.dataset_id,
            retrieval_strategy=retrieval_strategy,
            k=k,
        )

        for case in dataset.cases:
            try:
                result = self.evaluator.evaluate_case(
                    case=case,
                    k=k,
                )

                run.add_result(result)

            except Exception as exc:
                run.add_failure(
                    case_id=case.case_id,
                    error=str(exc),
                )

        return run