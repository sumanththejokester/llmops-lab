import pytest

from app.rag_evaluation.generation_metrics import (
    AnswerRelevanceMetric,
    CorrectnessMetric,
    FaithfulnessMetric,
    GenerationMetric,
    GenerationMetrics,
)


class FakeMetric(GenerationMetric):
    def __init__(self, score):
        self.score = score
        self.calls = []

    def evaluate(
        self,
        question,
        answer,
        context,
        expected_answer,
    ):
        self.calls.append(
            {
                "question": question,
                "answer": answer,
                "context": context,
                "expected_answer": expected_answer,
            }
        )
        return self.score


def test_generation_metric_is_abstract():
    with pytest.raises(TypeError):
        GenerationMetric()


def test_answer_relevance_metric_requires_evaluator():
    metric = AnswerRelevanceMetric()

    with pytest.raises(NotImplementedError):
        metric.evaluate(
            question="What is RAG?",
            answer="RAG retrieves relevant context.",
            context=["RAG retrieves context."],
            expected_answer="Retrieval augmented generation.",
        )


def test_faithfulness_metric_requires_evaluator():
    metric = FaithfulnessMetric()

    with pytest.raises(NotImplementedError):
        metric.evaluate(
            question="What is RAG?",
            answer="RAG retrieves relevant context.",
            context=["RAG retrieves context."],
            expected_answer="Retrieval augmented generation.",
        )


def test_correctness_metric_requires_evaluator():
    metric = CorrectnessMetric()

    with pytest.raises(NotImplementedError):
        metric.evaluate(
            question="What is RAG?",
            answer="RAG retrieves relevant context.",
            context=["RAG retrieves context."],
            expected_answer="Retrieval augmented generation.",
        )


def test_generation_metrics_evaluates_all_metrics():
    relevance = FakeMetric(0.9)
    faithfulness = FakeMetric(0.8)
    correctness = FakeMetric(0.7)

    metrics = GenerationMetrics(
        answer_relevance=relevance,
        faithfulness=faithfulness,
        correctness=correctness,
    )

    result = metrics.evaluate(
        question="What is RAG?",
        answer="RAG retrieves relevant context.",
        context=["RAG retrieves context."],
        expected_answer="Retrieval augmented generation.",
    )

    assert result.answer_relevance == 0.9
    assert result.faithfulness == 0.8
    assert result.correctness == 0.7


def test_generation_metrics_passes_inputs_to_metrics():
    relevance = FakeMetric(0.9)
    faithfulness = FakeMetric(0.8)
    correctness = FakeMetric(0.7)

    metrics = GenerationMetrics(
        answer_relevance=relevance,
        faithfulness=faithfulness,
        correctness=correctness,
    )

    context = ["Context one", "Context two"]

    metrics.evaluate(
        question="Question",
        answer="Answer",
        context=context,
        expected_answer="Expected",
    )

    expected_call = {
        "question": "Question",
        "answer": "Answer",
        "context": context,
        "expected_answer": "Expected",
    }

    assert relevance.calls == [expected_call]
    assert faithfulness.calls == [expected_call]
    assert correctness.calls == [expected_call]


def test_generation_metrics_returns_metric_result():
    metrics = GenerationMetrics(
        answer_relevance=FakeMetric(0.95),
        faithfulness=FakeMetric(0.85),
        correctness=FakeMetric(0.75),
    )

    result = metrics.evaluate(
        question="Q",
        answer="A",
        context=["C"],
        expected_answer="E",
    )

    assert result.to_dict() == {
        "answer_relevance": 0.95,
        "faithfulness": 0.85,
        "correctness": 0.75,
    }