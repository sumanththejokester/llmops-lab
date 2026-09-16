from unittest.mock import Mock

import pytest

from app.rag_evaluation.generation_evaluator import (
    RAGGenerationEvaluator,
)
from app.rag_evaluation.generation_models import (
    RAGGenerationEvaluationResult,
    RAGGenerationMetricResult,
)
from app.rag_evaluation.generation_runner import (
    RAGGenerationEvaluationRunner,
)
from app.rag_evaluation.llm_judge import JudgeResult
from app.rag_evaluation.models import (
    RAGEvaluationCase,
    RAGEvaluationDataset,
)


def make_dataset() -> RAGEvaluationDataset:
    return RAGEvaluationDataset(
        dataset_id="dataset-1",
        name="Test Dataset",
        cases=[
            RAGEvaluationCase(
                case_id="case-1",
                question="What is RAG?",
                expected_answer=(
                    "RAG combines retrieval with generation."
                ),
                relevant_chunks=[
                    "RAG retrieves relevant context.",
                    "The retrieved context is given to an LLM.",
                ],
            ),
            RAGEvaluationCase(
                case_id="case-2",
                question="What is an embedding?",
                expected_answer=(
                    "An embedding represents data as vectors."
                ),
                relevant_chunks=[
                    "Embeddings represent data as vectors.",
                ],
            ),
        ],
    )


def make_evaluator() -> Mock:
    judge = Mock()
    judge.provider = "ollama"
    judge.model = "qwen3:4b"

    evaluator = Mock(
        spec=RAGGenerationEvaluator,
    )
    evaluator.judge = judge

    evaluator.evaluate.side_effect = [
        RAGGenerationEvaluationResult(
            case_id="case-1",
            question="What is RAG?",
            expected_answer=(
                "RAG combines retrieval with generation."
            ),
            generated_answer=(
                "RAG retrieves context and uses an LLM "
                "to generate an answer."
            ),
            context=[
                "RAG retrieves relevant context.",
                "The retrieved context is given to an LLM.",
            ],
            metrics=RAGGenerationMetricResult(
                answer_relevance=0.9,
                faithfulness=0.8,
                correctness=0.9,
            ),
        ),
        RAGGenerationEvaluationResult(
            case_id="case-2",
            question="What is an embedding?",
            expected_answer=(
                "An embedding represents data as vectors."
            ),
            generated_answer=(
                "An embedding represents data as vectors."
            ),
            context=[
                "Embeddings represent data as vectors.",
            ],
            metrics=RAGGenerationMetricResult(
                answer_relevance=1.0,
                faithfulness=1.0,
                correctness=1.0,
            ),
        ),
    ]

    return evaluator


def test_runner_rejects_none_evaluator():
    with pytest.raises(ValueError):
        RAGGenerationEvaluationRunner(
            evaluator=None,
        )


def test_runner_rejects_invalid_dataset():
    runner = RAGGenerationEvaluationRunner(
        evaluator=make_evaluator(),
    )

    with pytest.raises(TypeError):
        runner.run(
            dataset="invalid",
            generated_answers={},
        )


def test_runner_rejects_invalid_generated_answers():
    runner = RAGGenerationEvaluationRunner(
        evaluator=make_evaluator(),
    )

    with pytest.raises(TypeError):
        runner.run(
            dataset=make_dataset(),
            generated_answers=[],
        )


def test_runner_evaluates_all_cases():
    evaluator = make_evaluator()

    runner = RAGGenerationEvaluationRunner(
        evaluator=evaluator,
    )

    run = runner.run(
        dataset=make_dataset(),
        generated_answers={
            "case-1": (
                "RAG retrieves context and uses "
                "an LLM to answer."
            ),
            "case-2": (
                "An embedding represents data "
                "as vectors."
            ),
        },
    )

    assert run.total_cases == 2
    assert run.evaluated_cases == 2
    assert run.failed_cases == 0

    assert len(run.results) == 2

    evaluator.evaluate.assert_any_call(
        case_id="case-1",
        question="What is RAG?",
        generated_answer=(
            "RAG retrieves context and uses "
            "an LLM to answer."
        ),
        context=[
            "RAG retrieves relevant context.",
            "The retrieved context is given to an LLM.",
        ],
        expected_answer=(
            "RAG combines retrieval with generation."
        ),
    )


def test_runner_records_missing_generated_answer():
    evaluator = Mock(
        spec=RAGGenerationEvaluator,
    )

    judge = Mock()
    judge.provider = "ollama"
    judge.model = "qwen3:4b"

    evaluator.judge = judge

    runner = RAGGenerationEvaluationRunner(
        evaluator=evaluator,
    )

    run = runner.run(
        dataset=make_dataset(),
        generated_answers={
            "case-1": "RAG retrieves context."
        },
    )

    assert run.total_cases == 2
    assert run.evaluated_cases == 0
    assert run.failed_cases == 2

    assert run.failures[0]["case_id"] == "case-1" or (
        run.failures[0]["case_id"] == "case-2"
    )


def test_runner_records_empty_generated_answer():
    evaluator = Mock(
        spec=RAGGenerationEvaluator,
    )

    judge = Mock()
    judge.provider = "ollama"
    judge.model = "qwen3:4b"

    evaluator.judge = judge

    runner = RAGGenerationEvaluationRunner(
        evaluator=evaluator,
    )

    run = runner.run(
        dataset=RAGEvaluationDataset(
            dataset_id="dataset-1",
            name="Test Dataset",
            cases=[
                RAGEvaluationCase(
                    case_id="case-1",
                    question="What is RAG?",
                    expected_answer="RAG retrieves context.",
                    relevant_chunks=[
                        "RAG retrieves context."
                    ],
                )
            ],
        ),
        generated_answers={
            "case-1": "   ",
        },
    )

    assert run.total_cases == 1
    assert run.evaluated_cases == 0
    assert run.failed_cases == 1
    assert run.failures[0]["case_id"] == "case-1"
    assert (
        run.failures[0]["error"]
        == "Generated answer cannot be empty."
    )


def test_runner_isolates_evaluation_failure():
    evaluator = Mock(
        spec=RAGGenerationEvaluator,
    )

    judge = Mock()
    judge.provider = "ollama"
    judge.model = "qwen3:4b"

    evaluator.judge = judge

    evaluator.evaluate.side_effect = [
        RuntimeError("Judge failed."),
        RAGGenerationEvaluationResult(
            case_id="case-2",
            question="What is an embedding?",
            expected_answer=(
                "An embedding represents data as vectors."
            ),
            generated_answer=(
                "An embedding represents data as vectors."
            ),
            context=[
                "Embeddings represent data as vectors.",
            ],
            metrics=RAGGenerationMetricResult(
                answer_relevance=1.0,
                faithfulness=1.0,
                correctness=1.0,
            ),
        ),
    ]

    runner = RAGGenerationEvaluationRunner(
        evaluator=evaluator,
    )

    run = runner.run(
        dataset=make_dataset(),
        generated_answers={
            "case-1": "RAG retrieves context.",
            "case-2": "Embeddings are vectors.",
        },
    )

    assert run.total_cases == 2
    assert run.evaluated_cases == 1
    assert run.failed_cases == 1

    assert run.results[0].case_id == "case-2"

    assert run.failures == [
        {
            "case_id": "case-1",
            "error": "Judge failed.",
        }
    ]


def test_runner_returns_correct_summary():
    evaluator = make_evaluator()

    runner = RAGGenerationEvaluationRunner(
        evaluator=evaluator,
    )

    run = runner.run(
        dataset=make_dataset(),
        generated_answers={
            "case-1": "RAG retrieves context.",
            "case-2": "Embeddings are vectors.",
        },
    )

    summary = run.summary()

    assert summary.total_cases == 2
    assert summary.evaluated_cases == 2
    assert summary.failed_cases == 0

    assert summary.answer_relevance == pytest.approx(0.95)
    assert summary.faithfulness == pytest.approx(0.9)
    assert summary.correctness == pytest.approx(0.95)