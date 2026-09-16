from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class RAGGenerationMetricResult:
    answer_relevance: float
    faithfulness: float
    correctness: float

    def __post_init__(self) -> None:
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

    def to_dict(self) -> dict[str, float]:
        return {
            "answer_relevance": self.answer_relevance,
            "faithfulness": self.faithfulness,
            "correctness": self.correctness,
        }


@dataclass(frozen=True)
class RAGGenerationEvaluationResult:
    case_id: str
    question: str
    expected_answer: str
    generated_answer: str
    context: list[str] = field(default_factory=list)
    metrics: RAGGenerationMetricResult | None = None
    judge_metadata: dict[str, Any] = field(
        default_factory=dict
    )

    def __post_init__(self) -> None:
        if not isinstance(self.case_id, str) or not self.case_id.strip():
            raise ValueError("case_id cannot be empty.")

        if not isinstance(self.question, str) or not self.question.strip():
            raise ValueError("question cannot be empty.")

        if (
            not isinstance(self.expected_answer, str)
            or not self.expected_answer.strip()
        ):
            raise ValueError(
                "expected_answer cannot be empty."
            )

        if (
            not isinstance(self.generated_answer, str)
            or not self.generated_answer.strip()
        ):
            raise ValueError(
                "generated_answer cannot be empty."
            )

        if not isinstance(self.context, list):
            raise TypeError(
                "context must be a list."
            )

        if not isinstance(self.judge_metadata, dict):
            raise TypeError(
                "judge_metadata must be a dictionary."
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "question": self.question,
            "expected_answer": self.expected_answer,
            "generated_answer": self.generated_answer,
            "context": list(self.context),
            "metrics": (
                self.metrics.to_dict()
                if self.metrics is not None
                else None
            ),
            "judge_metadata": dict(self.judge_metadata),
        }