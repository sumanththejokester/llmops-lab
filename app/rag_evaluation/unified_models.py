from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from app.rag_evaluation.generation_models import (
    RAGGenerationMetricResult,
)
from app.rag_evaluation.retrieval_metrics import (
    RetrievalMetricResult,
)


@dataclass(frozen=True)
class RAGUnifiedEvaluationResult:
    case_id: str
    question: str

    retrieved_chunks: list[str]
    relevant_chunks: list[str]

    generated_answer: str

    retrieval_metrics: RetrievalMetricResult
    generation_metrics: RAGGenerationMetricResult

    context: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.case_id.strip():
            raise ValueError(
                "case_id cannot be empty."
            )

        if not self.question.strip():
            raise ValueError(
                "question cannot be empty."
            )

        if not self.generated_answer.strip():
            raise ValueError(
                "generated_answer cannot be empty."
            )

        if not isinstance(
            self.retrieved_chunks,
            list,
        ):
            raise TypeError(
                "retrieved_chunks must be a list."
            )

        if not isinstance(
            self.relevant_chunks,
            list,
        ):
            raise TypeError(
                "relevant_chunks must be a list."
            )

        if not isinstance(
            self.context,
            list,
        ):
            raise TypeError(
                "context must be a list."
            )

        if not isinstance(
            self.metadata,
            dict,
        ):
            raise TypeError(
                "metadata must be a dictionary."
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "question": self.question,
            "retrieved_chunks": list(
                self.retrieved_chunks
            ),
            "relevant_chunks": list(
                self.relevant_chunks
            ),
            "generated_answer": self.generated_answer,
            "retrieval_metrics": {
                "recall_at_k": self.retrieval_metrics.recall_at_k,
                "precision_at_k": self.retrieval_metrics.precision_at_k,
                "reciprocal_rank": self.retrieval_metrics.reciprocal_rank,
                "k": self.retrieval_metrics.k,
            },
            "generation_metrics": (
                self.generation_metrics.to_dict()
            ),
            "context": list(self.context),
            "metadata": dict(self.metadata),
        }


@dataclass
class RAGUnifiedEvaluationSummary:
    total_cases: int
    evaluated_cases: int
    failed_cases: int

    recall_at_k: float
    precision_at_k: float
    reciprocal_rank: float

    answer_relevance: float
    faithfulness: float
    correctness: float

    def __post_init__(self) -> None:
        if self.total_cases < 0:
            raise ValueError(
                "total_cases cannot be negative."
            )

        if self.evaluated_cases < 0:
            raise ValueError(
                "evaluated_cases cannot be negative."
            )

        if self.failed_cases < 0:
            raise ValueError(
                "failed_cases cannot be negative."
            )

        if (
            self.evaluated_cases
            + self.failed_cases
            > self.total_cases
        ):
            raise ValueError(
                "evaluated_cases + failed_cases "
                "cannot exceed total_cases."
            )

        metrics = {
            "recall_at_k": self.recall_at_k,
            "precision_at_k": self.precision_at_k,
            "reciprocal_rank": self.reciprocal_rank,
            "answer_relevance": self.answer_relevance,
            "faithfulness": self.faithfulness,
            "correctness": self.correctness,
        }

        for name, value in metrics.items():
            if not 0.0 <= value <= 1.0:
                raise ValueError(
                    f"{name} must be between 0.0 and 1.0."
                )

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_cases": self.total_cases,
            "evaluated_cases": self.evaluated_cases,
            "failed_cases": self.failed_cases,
            "recall_at_k": self.recall_at_k,
            "precision_at_k": self.precision_at_k,
            "reciprocal_rank": self.reciprocal_rank,
            "answer_relevance": self.answer_relevance,
            "faithfulness": self.faithfulness,
            "correctness": self.correctness,
        }


@dataclass
class RAGUnifiedEvaluationRun:
    run_id: str
    dataset_id: str
    retrieval_strategy: str
    k: int

    judge_provider: str
    judge_model: str

    results: list[RAGUnifiedEvaluationResult] = field(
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
        if not self.run_id.strip():
            raise ValueError(
                "run_id cannot be empty."
            )

        if not self.dataset_id.strip():
            raise ValueError(
                "dataset_id cannot be empty."
            )

        if not self.retrieval_strategy.strip():
            raise ValueError(
                "retrieval_strategy cannot be empty."
            )

        if self.k <= 0:
            raise ValueError(
                "k must be greater than zero."
            )

        if not self.judge_provider.strip():
            raise ValueError(
                "judge_provider cannot be empty."
            )

        if not self.judge_model.strip():
            raise ValueError(
                "judge_model cannot be empty."
            )

    @property
    def total_cases(self) -> int:
        return len(self.results) + len(
            self.failures
        )

    @property
    def evaluated_cases(self) -> int:
        return len(self.results)

    @property
    def failed_cases(self) -> int:
        return len(self.failures)

    def add_result(
        self,
        result: RAGUnifiedEvaluationResult,
    ) -> None:
        if not isinstance(
            result,
            RAGUnifiedEvaluationResult,
        ):
            raise TypeError(
                "result must be a "
                "RAGUnifiedEvaluationResult."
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

    def summary(self) -> RAGUnifiedEvaluationSummary:
        if not self.results:
            return RAGUnifiedEvaluationSummary(
                total_cases=self.total_cases,
                evaluated_cases=0,
                failed_cases=self.failed_cases,
                recall_at_k=0.0,
                precision_at_k=0.0,
                reciprocal_rank=0.0,
                answer_relevance=0.0,
                faithfulness=0.0,
                correctness=0.0,
            )

        return RAGUnifiedEvaluationSummary(
            total_cases=self.total_cases,
            evaluated_cases=self.evaluated_cases,
            failed_cases=self.failed_cases,
            recall_at_k=sum(
                result.retrieval_metrics.recall_at_k
                for result in self.results
            ) / len(self.results),
            precision_at_k=sum(
                result.retrieval_metrics.precision_at_k
                for result in self.results
            ) / len(self.results),
            reciprocal_rank=sum(
                result.retrieval_metrics.reciprocal_rank
                for result in self.results
            ) / len(self.results),
            answer_relevance=sum(
                result.generation_metrics.answer_relevance
                for result in self.results
            ) / len(self.results),
            faithfulness=sum(
                result.generation_metrics.faithfulness
                for result in self.results
            ) / len(self.results),
            correctness=sum(
                result.generation_metrics.correctness
                for result in self.results
            ) / len(self.results),
        )