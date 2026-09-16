import pytest

from app.rag_evaluation.generation_models import (
    RAGGenerationEvaluationResult,
    RAGGenerationMetricResult,
)
from app.rag_evaluation.generation_run_models import (
    RAGGenerationEvaluationRun,
    RAGGenerationEvaluationSummary,
)


def make_result(
    case_id: str = "case-1",
    relevance: float = 0.9,
    faithfulness: float = 0.8,
    correctness: float = 0.7,
):
    return RAGGenerationEvaluationResult(
        case_id=case_id,
        question="What is RAG?",
        expected_answer="RAG combines retrieval and generation.",
        generated_answer="RAG retrieves context for generation.",
        context=["RAG retrieves relevant context."],
        metrics=RAGGenerationMetricResult(
            answer_relevance=relevance,
            faithfulness=faithfulness,
            correctness=correctness,
        ),
    )


def test_summary_to_dict():
    summary = RAGGenerationEvaluationSummary(
        total_cases=5,
        evaluated_cases=4,
        failed_cases=1,
        answer_relevance=0.8,
        faithfulness=0.7,
        correctness=0.9,
    )

    assert summary.to_dict() == {
        "total_cases": 5,
        "evaluated_cases": 4,
        "failed_cases": 1,
        "answer_relevance": 0.8,
        "faithfulness": 0.7,
        "correctness": 0.9,
    }


def test_summary_rejects_invalid_metric():
    with pytest.raises(ValueError):
        RAGGenerationEvaluationSummary(
            total_cases=1,
            evaluated_cases=1,
            failed_cases=0,
            answer_relevance=1.5,
            faithfulness=0.8,
            correctness=0.7,
        )


def test_summary_rejects_inconsistent_counts():
    with pytest.raises(ValueError):
        RAGGenerationEvaluationSummary(
            total_cases=2,
            evaluated_cases=2,
            failed_cases=1,
            answer_relevance=0.8,
            faithfulness=0.8,
            correctness=0.8,
        )


def test_run_starts_empty():
    run = RAGGenerationEvaluationRun(
        run_id="run-1",
        dataset_id="dataset-1",
        judge_provider="ollama",
        judge_model="qwen3:4b",
    )

    assert run.total_cases == 0
    assert run.evaluated_cases == 0
    assert run.failed_cases == 0


def test_run_adds_result():
    run = RAGGenerationEvaluationRun(
        run_id="run-1",
        dataset_id="dataset-1",
        judge_provider="ollama",
        judge_model="qwen3:4b",
    )

    result = make_result()

    run.add_result(result)

    assert run.total_cases == 1
    assert run.evaluated_cases == 1
    assert run.failed_cases == 0
    assert run.results[0] is result


def test_run_rejects_wrong_result_type():
    run = RAGGenerationEvaluationRun(
        run_id="run-1",
        dataset_id="dataset-1",
        judge_provider="ollama",
        judge_model="qwen3:4b",
    )

    with pytest.raises(TypeError):
        run.add_result("not a result")


def test_run_adds_failure():
    run = RAGGenerationEvaluationRun(
        run_id="run-1",
        dataset_id="dataset-1",
        judge_provider="ollama",
        judge_model="qwen3:4b",
    )

    run.add_failure(
        case_id="case-2",
        error="Judge failed.",
    )

    assert run.total_cases == 1
    assert run.evaluated_cases == 0
    assert run.failed_cases == 1
    assert run.failures == [
        {
            "case_id": "case-2",
            "error": "Judge failed.",
        }
    ]


def test_run_summary_averages_metrics():
    run = RAGGenerationEvaluationRun(
        run_id="run-1",
        dataset_id="dataset-1",
        judge_provider="ollama",
        judge_model="qwen3:4b",
    )

    run.add_result(
        make_result(
            case_id="case-1",
            relevance=1.0,
            faithfulness=0.8,
            correctness=0.6,
        )
    )

    run.add_result(
        make_result(
            case_id="case-2",
            relevance=0.8,
            faithfulness=0.6,
            correctness=1.0,
        )
    )

    summary = run.summary()

    assert summary.total_cases == 2
    assert summary.evaluated_cases == 2
    assert summary.failed_cases == 0

    assert summary.answer_relevance == pytest.approx(0.9)
    assert summary.faithfulness == pytest.approx(0.7)
    assert summary.correctness == pytest.approx(0.8)


def test_empty_run_summary():
    run = RAGGenerationEvaluationRun(
        run_id="run-1",
        dataset_id="dataset-1",
        judge_provider="ollama",
        judge_model="qwen3:4b",
    )

    summary = run.summary()

    assert summary.total_cases == 0
    assert summary.evaluated_cases == 0
    assert summary.failed_cases == 0
    assert summary.answer_relevance == 0.0
    assert summary.faithfulness == 0.0
    assert summary.correctness == 0.0


def test_run_tracks_failures_and_results():
    run = RAGGenerationEvaluationRun(
        run_id="run-1",
        dataset_id="dataset-1",
        judge_provider="ollama",
        judge_model="qwen3:4b",
    )

    run.add_result(make_result("case-1"))

    run.add_failure(
        case_id="case-2",
        error="Generation failed.",
    )

    assert run.total_cases == 2
    assert run.evaluated_cases == 1
    assert run.failed_cases == 1