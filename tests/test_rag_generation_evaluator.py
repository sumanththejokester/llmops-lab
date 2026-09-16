from app.rag_evaluation.generation_evaluator import (
    RAGGenerationEvaluator,
)


class FakeJudge:
    provider = "ollama"
    model = "qwen3:4b"

    def __init__(self):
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

        class Result:
            answer_relevance = 0.9
            faithfulness = 0.8
            correctness = 0.7
            reasoning = "Test reasoning."
            raw_response = (
                '{"answer_relevance":0.9,'
                '"faithfulness":0.8,'
                '"correctness":0.7}'
            )

        return Result()


def test_evaluator_returns_result():
    judge = FakeJudge()

    evaluator = RAGGenerationEvaluator(
        judge=judge,
    )

    result = evaluator.evaluate(
        case_id="case-1",
        question="What is RAG?",
        generated_answer=(
            "RAG retrieves information and uses it "
            "to generate an answer."
        ),
        context=[
            "RAG retrieves relevant information."
        ],
        expected_answer=(
            "RAG combines retrieval and generation."
        ),
    )

    assert result.case_id == "case-1"
    assert result.question == "What is RAG?"
    assert result.generated_answer.startswith("RAG")
    assert result.expected_answer.startswith("RAG")


def test_evaluator_maps_judge_scores():
    judge = FakeJudge()

    evaluator = RAGGenerationEvaluator(
        judge=judge,
    )

    result = evaluator.evaluate(
        case_id="case-1",
        question="Question",
        generated_answer="Answer",
        context=["Context"],
        expected_answer="Expected",
    )

    assert result.metrics is not None
    assert result.metrics.answer_relevance == 0.9
    assert result.metrics.faithfulness == 0.8
    assert result.metrics.correctness == 0.7


def test_evaluator_passes_inputs_to_judge():
    judge = FakeJudge()

    evaluator = RAGGenerationEvaluator(
        judge=judge,
    )

    context = [
        "Context one",
        "Context two",
    ]

    evaluator.evaluate(
        case_id="case-1",
        question="Question",
        generated_answer="Generated",
        context=context,
        expected_answer="Expected",
    )

    assert judge.calls == [
        {
            "question": "Question",
            "answer": "Generated",
            "context": context,
            "expected_answer": "Expected",
        }
    ]


def test_evaluator_stores_judge_metadata():
    judge = FakeJudge()

    evaluator = RAGGenerationEvaluator(
        judge=judge,
    )

    result = evaluator.evaluate(
        case_id="case-1",
        question="Question",
        generated_answer="Answer",
        context=["Context"],
        expected_answer="Expected",
    )

    assert result.judge_metadata["provider"] == "ollama"
    assert result.judge_metadata["model"] == "qwen3:4b"
    assert result.judge_metadata["reasoning"] == (
        "Test reasoning."
    )
    assert "raw_response" in result.judge_metadata