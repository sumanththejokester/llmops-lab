from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from app.rag_evaluation.generation_models import (
    RAGGenerationEvaluationResult,
)


@dataclass
class RAGGenerationEvaluationSummary:
    total_cases: int
    evaluated_cases: int
    failed_cases: int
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
            self.evaluated_cases + self.failed_cases
            > self.total_cases
        ):
            raise ValueError(
                "evaluated_cases + failed_cases "
                "cannot exceed total_cases."
            )

        metrics = {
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
            "answer_relevance": self.answer_relevance,
            "faithfulness": self.faithfulness,
            "correctness": self.correctness,
        }


@dataclass
class RAGGenerationEvaluationRun:
    run_id: str
    dataset_id: str
    judge_provider: str
    judge_model: str
    results: list[RAGGenerationEvaluationResult] = field(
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
            raise ValueError(
                "run_id cannot be empty."
            )

        if (
            not isinstance(self.dataset_id, str)
            or not self.dataset_id.strip()
        ):
            raise ValueError(
                "dataset_id cannot be empty."
            )

        if (
            not isinstance(self.judge_provider, str)
            or not self.judge_provider.strip()
        ):
            raise ValueError(
                "judge_provider cannot be empty."
            )

        if (
            not isinstance(self.judge_model, str)
            or not self.judge_model.strip()
        ):
            raise ValueError(
                "judge_model cannot be empty."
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
        result: RAGGenerationEvaluationResult,
    ) -> None:
        if not isinstance(
            result,
            RAGGenerationEvaluationResult,
        ):
            raise TypeError(
                "result must be a "
                "RAGGenerationEvaluationResult."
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

    def summary(
        self,
    ) -> RAGGenerationEvaluationSummary:
        if not self.results:
            return RAGGenerationEvaluationSummary(
                total_cases=self.total_cases,
                evaluated_cases=0,
                failed_cases=self.failed_cases,
                answer_relevance=0.0,
                faithfulness=0.0,
                correctness=0.0,
            )

        valid_results = [
            result
            for result in self.results
            if result.metrics is not None
        ]

        if not valid_results:
            return RAGGenerationEvaluationSummary(
                total_cases=self.total_cases,
                evaluated_cases=self.evaluated_cases,
                failed_cases=self.failed_cases,
                answer_relevance=0.0,
                faithfulness=0.0,
                correctness=0.0,
            )

        return RAGGenerationEvaluationSummary(
            total_cases=self.total_cases,
            evaluated_cases=self.evaluated_cases,
            failed_cases=self.failed_cases,
            answer_relevance=sum(
                result.metrics.answer_relevance
                for result in valid_results
            ) / len(valid_results),
            faithfulness=sum(
                result.metrics.faithfulness
                for result in valid_results
            ) / len(valid_results),
            correctness=sum(
                result.metrics.correctness
                for result in valid_results
            ) / len(valid_results),
        )