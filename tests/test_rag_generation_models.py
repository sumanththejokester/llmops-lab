import pytest

from app.rag_evaluation.generation_models import (
    RAGGenerationEvaluationResult,
    RAGGenerationMetricResult,
)


def make_metrics():
    return RAGGenerationMetricResult(
        answer_relevance=0.9,
        faithfulness=0.8,
        correctness=0.95,
    )


def test_generation_metric_result():
    result = make_metrics()

    assert result.answer_relevance == 0.9
    assert result.faithfulness == 0.8
    assert result.correctness == 0.95


def test_generation_metric_result_to_dict():
    result = make_metrics()

    data = result.to_dict()

    assert data == {
        "answer_relevance": 0.9,
        "faithfulness": 0.8,
        "correctness": 0.95,
    }


def test_generation_metric_result_accepts_boundaries():
    result = RAGGenerationMetricResult(
        answer_relevance=0.0,
        faithfulness=1.0,
        correctness=0.5,
    )

    assert result.answer_relevance == 0.0
    assert result.faithfulness == 1.0


@pytest.mark.parametrize(
    "field_name",
    [
        "answer_relevance",
        "faithfulness",
        "correctness",
    ],
)
def test_generation_metric_result_rejects_values_above_one(
    field_name,
):
    values = {
        "answer_relevance": 0.5,
        "faithfulness": 0.5,
        "correctness": 0.5,
    }

    values[field_name] = 1.01

    with pytest.raises(ValueError):
        RAGGenerationMetricResult(**values)


@pytest.mark.parametrize(
    "field_name",
    [
        "answer_relevance",
        "faithfulness",
        "correctness",
    ],
)
def test_generation_metric_result_rejects_negative_values(
    field_name,
):
    values = {
        "answer_relevance": 0.5,
        "faithfulness": 0.5,
        "correctness": 0.5,
    }

    values[field_name] = -0.01

    with pytest.raises(ValueError):
        RAGGenerationMetricResult(**values)


def test_generation_evaluation_result():
    result = RAGGenerationEvaluationResult(
        case_id="case-001",
        question="What is the deadline?",
        expected_answer="December 31.",
        generated_answer="The deadline is December 31.",
        context=[
            "The project deadline is December 31."
        ],
        metrics=make_metrics(),
    )

    assert result.case_id == "case-001"
    assert result.question == "What is the deadline?"
    assert result.expected_answer == "December 31."
    assert result.generated_answer == (
        "The deadline is December 31."
    )
    assert len(result.context) == 1
    assert result.metrics == make_metrics()


def test_generation_evaluation_result_without_metrics():
    result = RAGGenerationEvaluationResult(
        case_id="case-001",
        question="What is the deadline?",
        expected_answer="December 31.",
        generated_answer="The deadline is December 31.",
    )

    assert result.metrics is None
    assert result.context == []


def test_generation_evaluation_result_to_dict():
    result = RAGGenerationEvaluationResult(
        case_id="case-001",
        question="What is the deadline?",
        expected_answer="December 31.",
        generated_answer="The deadline is December 31.",
        context=[
            "The project deadline is December 31."
        ],
        metrics=make_metrics(),
        judge_metadata={
            "judge_model": "qwen3:4b",
        },
    )

    data = result.to_dict()

    assert data["case_id"] == "case-001"
    assert data["generated_answer"] == (
        "The deadline is December 31."
    )
    assert data["context"] == [
        "The project deadline is December 31."
    ]
    assert data["metrics"]["faithfulness"] == 0.8
    assert data["judge_metadata"]["judge_model"] == (
        "qwen3:4b"
    )


def test_generation_evaluation_result_rejects_empty_answer():
    with pytest.raises(ValueError):
        RAGGenerationEvaluationResult(
            case_id="case-001",
            question="What is the deadline?",
            expected_answer="December 31.",
            generated_answer="",
        )


def test_generation_evaluation_result_rejects_invalid_context():
    with pytest.raises(TypeError):
        RAGGenerationEvaluationResult(
            case_id="case-001",
            question="What is the deadline?",
            expected_answer="December 31.",
            generated_answer="December 31.",
            context="not-a-list",
        )