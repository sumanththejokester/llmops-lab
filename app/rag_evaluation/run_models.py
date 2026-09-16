from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from app.rag_evaluation.retrieval_evaluator import (
    RAGEvaluationRetrievalResult,
)


@dataclass
class RAGEvaluationSummary:
    total_cases: int
    evaluated_cases: int
    failed_cases: int
    recall_at_k: float
    precision_at_k: float
    reciprocal_rank: float

    def __post_init__(self) -> None:
        if self.total_cases < 0:
            raise ValueError("total_cases cannot be negative.")

        if self.evaluated_cases < 0:
            raise ValueError(
                "evaluated_cases cannot be negative."
            )

        if self.failed_cases < 0:
            raise ValueError(
                "failed_cases cannot be negative."
            )

        if (
            self.evaluated_cases + self.failed_cases
            > self.total_cases
        ):
            raise ValueError(
                "evaluated_cases + failed_cases "
                "cannot exceed total_cases."
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_cases": self.total_cases,
            "evaluated_cases": self.evaluated_cases,
            "failed_cases": self.failed_cases,
            "recall_at_k": self.recall_at_k,
            "precision_at_k": self.precision_at_k,
            "reciprocal_rank": self.reciprocal_rank,
        }


@dataclass
class RAGEvaluationRun:
    run_id: str
    dataset_id: str
    retrieval_strategy: str
    k: int
    results: list[RAGEvaluationRetrievalResult] = field(
        default_factory=list
    )
    failures: list[dict[str, Any]] = field(
        default_factory=list
    )
    metadata: dict[str, Any] = field(
        default_factory=dict
    )
    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    def __post_init__(self) -> None:
        if not isinstance(self.run_id, str) or not self.run_id.strip():
            raise ValueError("run_id cannot be empty.")

        if (
            not isinstance(self.dataset_id, str)
            or not self.dataset_id.strip()
        ):
            raise ValueError(
                "dataset_id cannot be empty."
            )

        if (
            not isinstance(self.retrieval_strategy, str)
            or not self.retrieval_strategy.strip()
        ):
            raise ValueError(
                "retrieval_strategy cannot be empty."
            )

        if self.k <= 0:
            raise ValueError(
                "k must be greater than zero."
            )

    @property
    def total_cases(self) -> int:
        return len(self.results) + len(self.failures)

    @property
    def evaluated_cases(self) -> int:
        return len(self.results)

    @property
    def failed_cases(self) -> int:
        return len(self.failures)

    def add_result(
        self,
        result: RAGEvaluationRetrievalResult,
    ) -> None:
        if not isinstance(
            result,
            RAGEvaluationRetrievalResult,
        ):
            raise TypeError(
                "result must be a "
                "RAGEvaluationRetrievalResult."
            )

        self.results.append(result)

    def add_failure(
        self,
        case_id: str,
        error: str,
    ) -> None:
        if not case_id:
            raise ValueError(
                "case_id cannot be empty."
            )

        self.failures.append(
            {
                "case_id": case_id,
                "error": error,
            }
        )

    def summary(self) -> RAGEvaluationSummary:
        if not self.results:
            return RAGEvaluationSummary(
                total_cases=self.total_cases,
                evaluated_cases=0,
                failed_cases=self.failed_cases,
                recall_at_k=0.0,
                precision_at_k=0.0,
                reciprocal_rank=0.0,
            )

        return RAGEvaluationSummary(
            total_cases=self.total_cases,
            evaluated_cases=self.evaluated_cases,
            failed_cases=self.failed_cases,
            recall_at_k=sum(
                result.metrics.recall_at_k
                for result in self.results
            ) / len(self.results),
            precision_at_k=sum(
                result.metrics.precision_at_k
                for result in self.results
            ) / len(self.results),
            reciprocal_rank=sum(
                result.metrics.reciprocal_rank
                for result in self.results
            ) / len(self.results),
        )