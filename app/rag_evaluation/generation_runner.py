from __future__ import annotations

from uuid import uuid4

from app.rag_evaluation.generation_evaluator import (
    RAGGenerationEvaluator,
)
from app.rag_evaluation.generation_models import (
    RAGGenerationEvaluationResult,
)
from app.rag_evaluation.generation_run_models import (
    RAGGenerationEvaluationRun,
)
from app.rag_evaluation.models import RAGEvaluationDataset


class RAGGenerationEvaluationRunner:
    """Run generation evaluation across an entire dataset."""

    def __init__(
        self,
        evaluator: RAGGenerationEvaluator,
    ) -> None:
        if evaluator is None:
            raise ValueError(
                "evaluator cannot be None."
            )

        self.evaluator = evaluator

    def run(
        self,
        dataset: RAGEvaluationDataset,
        generated_answers: dict[str, str],
        generated_contexts: dict[str, list[str]] | None = None,
    ) -> RAGGenerationEvaluationRun:
        if not isinstance(
            dataset,
            RAGEvaluationDataset,
        ):
            raise TypeError(
                "dataset must be a RAGEvaluationDataset."
            )

        if not isinstance(
            generated_answers,
            dict,
        ):
            raise TypeError(
                "generated_answers must be a dictionary."
            )

        if generated_contexts is not None and not isinstance(
            generated_contexts,
            dict,
        ):
            raise TypeError(
                "generated_contexts must be a dictionary."
            )

        judge = self.evaluator.judge

        run = RAGGenerationEvaluationRun(
            run_id=str(uuid4()),
            dataset_id=dataset.dataset_id,
            judge_provider=judge.provider,
            judge_model=judge.model,
        )

        for case in dataset.cases:
            try:
                if case.case_id not in generated_answers:
                    raise ValueError(
                        "Generated answer not found for "
                        f"case '{case.case_id}'."
                    )

                generated_answer = generated_answers[
                    case.case_id
                ]

                if (
                    not isinstance(generated_answer, str)
                    or not generated_answer.strip()
                ):
                    raise ValueError(
                        "Generated answer cannot be empty."
                    )

                if generated_contexts is not None:
                    context = generated_contexts.get(
                        case.case_id,
                        [],
                    )
                else:
                    context = list(
                        case.relevant_chunks
                    )

                if not isinstance(context, list):
                    raise TypeError(
                        "Generated context must be a list."
                    )

                if not all(
                    isinstance(item, str)
                    for item in context
                ):
                    raise TypeError(
                        "Generated context must contain "
                        "only strings."
                    )

                result = self.evaluator.evaluate(
                    case_id=case.case_id,
                    question=case.question,
                    generated_answer=generated_answer,
                    context=context,
                    expected_answer=case.expected_answer,
                )

                if not isinstance(
                    result,
                    RAGGenerationEvaluationResult,
                ):
                    raise TypeError(
                        "evaluator must return a "
                        "RAGGenerationEvaluationResult."
                    )

                run.add_result(result)

            except Exception as exc:
                run.add_failure(
                    case_id=case.case_id,
                    error=str(exc),
                )

        return run