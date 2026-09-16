from __future__ import annotations

from app.rag_evaluation.generation_models import (
    RAGGenerationEvaluationResult,
    RAGGenerationMetricResult,
)
from app.rag_evaluation.llm_judge import RAGLLMJudge


class RAGGenerationEvaluator:
    """Evaluate generated RAG answers using an LLM judge."""

    def __init__(
        self,
        judge: RAGLLMJudge,
    ) -> None:
        self.judge = judge

    def evaluate(
        self,
        case_id: str,
        question: str,
        generated_answer: str,
        context: list[str],
        expected_answer: str,
    ) -> RAGGenerationEvaluationResult:
        judge_result = self.judge.evaluate(
            question=question,
            answer=generated_answer,
            context=context,
            expected_answer=expected_answer,
        )

        metrics = RAGGenerationMetricResult(
            answer_relevance=judge_result.answer_relevance,
            faithfulness=judge_result.faithfulness,
            correctness=judge_result.correctness,
        )

        return RAGGenerationEvaluationResult(
            case_id=case_id,
            question=question,
            expected_answer=expected_answer,
            generated_answer=generated_answer,
            context=context,
            metrics=metrics,
            judge_metadata={
                "provider": self.judge.provider,
                "model": self.judge.model,
                "reasoning": judge_result.reasoning,
                "raw_response": judge_result.raw_response,
            },
        )