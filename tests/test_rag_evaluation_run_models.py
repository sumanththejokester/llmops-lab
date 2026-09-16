import pytest

from app.rag_evaluation.retrieval_evaluator import (
    RAGEvaluationRetrievalResult,
)
from app.rag_evaluation.retrieval_metrics import (
    RetrievalMetricResult,
)
from app.rag_evaluation.run_models import (
    RAGEvaluationRun,
    RAGEvaluationSummary,
)


def make_result(
    case_id: str,
    recall: float,
    precision: float,
    reciprocal_rank: float,
):
    return RAGEvaluationRetrievalResult(
        case_id=case_id,
        question=f"Question for {case_id}",
        retrieved_chunks=["chunk-1"],
        relevant_chunks=["chunk-1"],
        metrics=RetrievalMetricResult(
            recall_at_k=recall,
            precision_at_k=precision,
            reciprocal_rank=reciprocal_rank,
            k=5,
        ),
    )


def test_summary_model():
    summary = RAGEvaluationSummary(
        total_cases=10,
        evaluated_cases=8,
        failed_cases=2,
        recall_at_k=0.75,
        precision_at_k=0.60,
        reciprocal_rank=0.80,
    )

    assert summary.total_cases == 10
    assert summary.evaluated_cases == 8
    assert summary.failed_cases == 2
    assert summary.recall_at_k == 0.75
    assert summary.precision_at_k == 0.60
    assert summary.reciprocal_rank == 0.80


def test_summary_to_dict():
    summary = RAGEvaluationSummary(
        total_cases=2,
        evaluated_cases=2,
        failed_cases=0,
        recall_at_k=0.5,
        precision_at_k=0.4,
        reciprocal_rank=0.75,
    )

    data = summary.to_dict()

    assert data["total_cases"] == 2
    assert data["evaluated_cases"] == 2
    assert data["failed_cases"] == 0
    assert data["recall_at_k"] == 0.5


def test_run_starts_empty():
    run = RAGEvaluationRun(
        run_id="run-001",
        dataset_id="dataset-001",
        retrieval_strategy="dense",
        k=5,
    )

    assert run.total_cases == 0
    assert run.evaluated_cases == 0
    assert run.failed_cases == 0
    assert run.results == []
    assert run.failures == []


def test_run_add_result():
    run = RAGEvaluationRun(
        run_id="run-001",
        dataset_id="dataset-001",
        retrieval_strategy="dense",
        k=5,
    )

    result = make_result(
        "case-001",
        recall=1.0,
        precision=0.5,
        reciprocal_rank=1.0,
    )

    run.add_result(result)

    assert run.total_cases == 1
    assert run.evaluated_cases == 1
    assert run.failed_cases == 0
    assert run.results[0] == result


def test_run_add_failure():
    run = RAGEvaluationRun(
        run_id="run-001",
        dataset_id="dataset-001",
        retrieval_strategy="dense",
        k=5,
    )

    run.add_failure(
        case_id="case-002",
        error="Retrieval failed.",
    )

    assert run.total_cases == 1
    assert run.evaluated_cases == 0
    assert run.failed_cases == 1
    assert run.failures[0]["case_id"] == "case-002"


def test_run_summary_aggregates_results():
    run = RAGEvaluationRun(
        run_id="run-001",
        dataset_id="dataset-001",
        retrieval_strategy="dense",
        k=5,
    )

    run.add_result(
        make_result(
            "case-001",
            recall=1.0,
            precision=0.5,
            reciprocal_rank=1.0,
        )
    )

    run.add_result(
        make_result(
            "case-002",
            recall=0.5,
            precision=0.25,
            reciprocal_rank=0.5,
        )
    )

    summary = run.summary()

    assert summary.total_cases == 2
    assert summary.evaluated_cases == 2
    assert summary.failed_cases == 0

    assert summary.recall_at_k == pytest.approx(0.75)
    assert summary.precision_at_k == pytest.approx(0.375)
    assert summary.reciprocal_rank == pytest.approx(0.75)


def test_run_summary_handles_failures():
    run = RAGEvaluationRun(
        run_id="run-001",
        dataset_id="dataset-001",
        retrieval_strategy="dense",
        k=5,
    )

    run.add_result(
        make_result(
            "case-001",
            recall=1.0,
            precision=1.0,
            reciprocal_rank=1.0,
        )
    )

    run.add_failure(
        case_id="case-002",
        error="Something went wrong.",
    )

    summary = run.summary()

    assert summary.total_cases == 2
    assert summary.evaluated_cases == 1
    assert summary.failed_cases == 1

    assert summary.recall_at_k == 1.0
    assert summary.precision_at_k == 1.0
    assert summary.reciprocal_rank == 1.0


def test_empty_run_summary():
    run = RAGEvaluationRun(
        run_id="run-001",
        dataset_id="dataset-001",
        retrieval_strategy="dense",
        k=5,
    )

    summary = run.summary()

    assert summary.total_cases == 0
    assert summary.evaluated_cases == 0
    assert summary.failed_cases == 0

    assert summary.recall_at_k == 0.0
    assert summary.precision_at_k == 0.0
    assert summary.reciprocal_rank == 0.0


def test_invalid_k():
    with pytest.raises(ValueError):
        RAGEvaluationRun(
            run_id="run-001",
            dataset_id="dataset-001",
            retrieval_strategy="dense",
            k=0,
        )


def test_invalid_result_type():
    run = RAGEvaluationRun(
        run_id="run-001",
        dataset_id="dataset-001",
        retrieval_strategy="dense",
        k=5,
    )

    with pytest.raises(TypeError):
        run.add_result("not-a-result")