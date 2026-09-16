from __future__ import annotations

from abc import ABC, abstractmethod

from app.rag_evaluation.generation_models import (
    RAGGenerationMetricResult,
)


class GenerationMetric(ABC):
    """Interface for evaluating a generated RAG answer."""

    @abstractmethod
    def evaluate(
        self,
        question: str,
        answer: str,
        context: list[str],
        expected_answer: str,
    ) -> float:
        """Return a normalized score between 0 and 1."""
        raise NotImplementedError


class AnswerRelevanceMetric(GenerationMetric):
    """Evaluate how relevant an answer is to the question."""

    def evaluate(
        self,
        question: str,
        answer: str,
        context: list[str],
        expected_answer: str,
    ) -> float:
        raise NotImplementedError(
            "Answer relevance evaluation requires an evaluator."
        )


class FaithfulnessMetric(GenerationMetric):
    """Evaluate whether the answer is supported by context."""

    def evaluate(
        self,
        question: str,
        answer: str,
        context: list[str],
        expected_answer: str,
    ) -> float:
        raise NotImplementedError(
            "Faithfulness evaluation requires an evaluator."
        )


class CorrectnessMetric(GenerationMetric):
    """Evaluate whether the answer matches the expected answer."""

    def evaluate(
        self,
        question: str,
        answer: str,
        context: list[str],
        expected_answer: str,
    ) -> float:
        raise NotImplementedError(
            "Correctness evaluation requires an evaluator."
        )


class GenerationMetrics:
    """Container for generation evaluation metrics."""

    def __init__(
        self,
        answer_relevance: GenerationMetric,
        faithfulness: GenerationMetric,
        correctness: GenerationMetric,
    ) -> None:
        self.answer_relevance = answer_relevance
        self.faithfulness = faithfulness
        self.correctness = correctness

    def evaluate(
        self,
        question: str,
        answer: str,
        context: list[str],
        expected_answer: str,
    ) -> RAGGenerationMetricResult:
        return RAGGenerationMetricResult(
            answer_relevance=self.answer_relevance.evaluate(
                question=question,
                answer=answer,
                context=context,
                expected_answer=expected_answer,
            ),
            faithfulness=self.faithfulness.evaluate(
                question=question,
                answer=answer,
                context=context,
                expected_answer=expected_answer,
            ),
            correctness=self.correctness.evaluate(
                question=question,
                answer=answer,
                context=context,
                expected_answer=expected_answer,
            ),
        )