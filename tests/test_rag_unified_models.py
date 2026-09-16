import pytest

from app.rag_evaluation.generation_models import (
    RAGGenerationMetricResult,
)
from app.rag_evaluation.retrieval_metrics import (
    RetrievalMetricResult,
)
from app.rag_evaluation.unified_models import (
    RAGUnifiedEvaluationResult,
    RAGUnifiedEvaluationRun,
    RAGUnifiedEvaluationSummary,
)


def make_result(
    case_id="case-1",
    recall=1.0,
    precision=0.8,
    rr=1.0,
    relevance=0.9,
    faithfulness=0.8,
    correctness=1.0,
):
    return RAGUnifiedEvaluationResult(
        case_id=case_id,
        question="What is RAG?",
        retrieved_chunks=["chunk-1", "chunk-2"],
        relevant_chunks=["chunk-1"],
        generated_answer="RAG retrieves context.",
        retrieval_metrics=RetrievalMetricResult(
            recall_at_k=recall,
            precision_at_k=precision,
            reciprocal_rank=rr,
            k=5,
        ),
        generation_metrics=RAGGenerationMetricResult(
            answer_relevance=relevance,
            faithfulness=faithfulness,
            correctness=correctness,
        ),
        context=["RAG retrieves context."],
    )


def test_result_to_dict():
    result = make_result()

    data = result.to_dict()

    assert data["case_id"] == "case-1"
    assert data["retrieval_metrics"]["recall_at_k"] == 1.0
    assert data["generation_metrics"]["correctness"] == 1.0


def test_result_rejects_empty_answer():
    with pytest.raises(ValueError):
        RAGUnifiedEvaluationResult(
            case_id="case-1",
            question="What is RAG?",
            retrieved_chunks=[],
            relevant_chunks=[],
            generated_answer="",
            retrieval_metrics=RetrievalMetricResult(
                recall_at_k=0.0,
                precision_at_k=0.0,
                reciprocal_rank=0.0,
                k=5,
            ),
            generation_metrics=RAGGenerationMetricResult(
                answer_relevance=0.0,
                faithfulness=0.0,
                correctness=0.0,
            ),
        )


def test_summary_to_dict():
    summary = RAGUnifiedEvaluationSummary(
        total_cases=2,
        evaluated_cases=2,
        failed_cases=0,
        recall_at_k=1.0,
        precision_at_k=0.8,
        reciprocal_rank=1.0,
        answer_relevance=0.9,
        faithfulness=0.8,
        correctness=1.0,
    )

    assert summary.to_dict() == {
        "total_cases": 2,
        "evaluated_cases": 2,
        "failed_cases": 0,
        "recall_at_k": 1.0,
        "precision_at_k": 0.8,
        "reciprocal_rank": 1.0,
        "answer_relevance": 0.9,
        "faithfulness": 0.8,
        "correctness": 1.0,
    }


def test_summary_rejects_invalid_metric():
    with pytest.raises(ValueError):
        RAGUnifiedEvaluationSummary(
            total_cases=1,
            evaluated_cases=1,
            failed_cases=0,
            recall_at_k=2.0,
            precision_at_k=0.8,
            reciprocal_rank=1.0,
            answer_relevance=0.9,
            faithfulness=0.8,
            correctness=1.0,
        )


def test_run_starts_empty():
    run = RAGUnifiedEvaluationRun(
        run_id="run-1",
        dataset_id="dataset-1",
        retrieval_strategy="hybrid",
        k=5,
        judge_provider="ollama",
        judge_model="qwen3:4b",
    )

    assert run.total_cases == 0
    assert run.evaluated_cases == 0
    assert run.failed_cases == 0


def test_run_adds_result():
    run = RAGUnifiedEvaluationRun(
        run_id="run-1",
        dataset_id="dataset-1",
        retrieval_strategy="hybrid",
        k=5,
        judge_provider="ollama",
        judge_model="qwen3:4b",
    )

    result = make_result()

    run.add_result(result)

    assert run.total_cases == 1
    assert run.evaluated_cases == 1


def test_run_rejects_wrong_result_type():
    run = RAGUnifiedEvaluationRun(
        run_id="run-1",
        dataset_id="dataset-1",
        retrieval_strategy="hybrid",
        k=5,
        judge_provider="ollama",
        judge_model="qwen3:4b",
    )

    with pytest.raises(TypeError):
        run.add_result("invalid")


def test_run_adds_failure():
    run = RAGUnifiedEvaluationRun(
        run_id="run-1",
        dataset_id="dataset-1",
        retrieval_strategy="hybrid",
        k=5,
        judge_provider="ollama",
        judge_model="qwen3:4b",
    )

    run.add_failure(
        "case-2",
        "Judge failed.",
    )

    assert run.total_cases == 1
    assert run.failed_cases == 1


def test_run_summary_averages_all_metrics():
    run = RAGUnifiedEvaluationRun(
        run_id="run-1",
        dataset_id="dataset-1",
        retrieval_strategy="hybrid",
        k=5,
        judge_provider="ollama",
        judge_model="qwen3:4b",
    )

    run.add_result(
        make_result(
            case_id="case-1",
            recall=1.0,
            precision=0.8,
            rr=1.0,
            relevance=0.9,
            faithfulness=0.8,
            correctness=1.0,
        )
    )

    run.add_result(
        make_result(
            case_id="case-2",
            recall=0.5,
            precision=0.6,
            rr=0.5,
            relevance=0.7,
            faithfulness=0.6,
            correctness=0.8,
        )
    )

    summary = run.summary()

    assert summary.recall_at_k == pytest.approx(0.75)
    assert summary.precision_at_k == pytest.approx(0.7)
    assert summary.reciprocal_rank == pytest.approx(0.75)

    assert summary.answer_relevance == pytest.approx(0.8)
    assert summary.faithfulness == pytest.approx(0.7)
    assert summary.correctness == pytest.approx(0.9)


def test_empty_run_summary():
    run = RAGUnifiedEvaluationRun(
        run_id="run-1",
        dataset_id="dataset-1",
        retrieval_strategy="hybrid",
        k=5,
        judge_provider="ollama",
        judge_model="qwen3:4b",
    )

    summary = run.summary()

    assert summary.total_cases == 0
    assert summary.evaluated_cases == 0
    assert summary.failed_cases == 0

    assert summary.recall_at_k == 0.0
    assert summary.answer_relevance == 0.0