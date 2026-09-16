import pytest

from app.rag_evaluation.llm_judge import (
    JudgeResult,
    RAGLLMJudge,
)


class FakeGateway:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def generate(self, **kwargs):
        self.calls.append(kwargs)

        class Result:
            text = self.response

        return Result()


def test_judge_result_accepts_valid_scores():
    result = JudgeResult(
        answer_relevance=0.9,
        faithfulness=0.8,
        correctness=0.7,
    )

    assert result.answer_relevance == 0.9
    assert result.faithfulness == 0.8
    assert result.correctness == 0.7


def test_judge_result_rejects_invalid_score():
    with pytest.raises(ValueError):
        JudgeResult(
            answer_relevance=1.1,
            faithfulness=0.8,
            correctness=0.7,
        )


def test_build_prompt_contains_inputs():
    gateway = FakeGateway("{}")

    judge = RAGLLMJudge(
        gateway=gateway,
    )

    prompt = judge.build_prompt(
        question="What is RAG?",
        answer="RAG retrieves relevant context.",
        context=[
            "RAG retrieves information from a knowledge base."
        ],
        expected_answer=(
            "RAG combines retrieval with generation."
        ),
    )

    assert "What is RAG?" in prompt
    assert "RAG retrieves relevant context." in prompt
    assert "RAG retrieves information" in prompt
    assert "RAG combines retrieval" in prompt


def test_parse_valid_json():
    response = """
    {
        "answer_relevance": 0.9,
        "faithfulness": 0.8,
        "correctness": 0.7,
        "reasoning": "The answer is mostly supported."
    }
    """

    result = RAGLLMJudge._parse_response(response)

    assert result["answer_relevance"] == 0.9
    assert result["faithfulness"] == 0.8
    assert result["correctness"] == 0.7
    assert result["reasoning"] == (
        "The answer is mostly supported."
    )


def test_parse_json_inside_markdown():
    response = """```json
{
    "answer_relevance": 1.0,
    "faithfulness": 0.9,
    "correctness": 0.8
}
```"""

    result = RAGLLMJudge._parse_response(response)

    assert result["answer_relevance"] == 1.0
    assert result["faithfulness"] == 0.9
    assert result["correctness"] == 0.8


def test_parse_json_embedded_in_extra_text():
    response = """
    Here is the evaluation:

    {
        "answer_relevance": 0.8,
        "faithfulness": 0.7,
        "correctness": 0.9
    }
    """

    result = RAGLLMJudge._parse_response(response)

    assert result["answer_relevance"] == 0.8
    assert result["faithfulness"] == 0.7
    assert result["correctness"] == 0.9


def test_parse_rejects_invalid_json():
    with pytest.raises(ValueError):
        RAGLLMJudge._parse_response(
            "This is not JSON."
        )


def test_parse_rejects_missing_fields():
    response = """
    {
        "answer_relevance": 0.9
    }
    """

    with pytest.raises(ValueError):
        RAGLLMJudge._parse_response(response)


def test_parse_rejects_invalid_score():
    response = """
    {
        "answer_relevance": 1.5,
        "faithfulness": 0.8,
        "correctness": 0.7
    }
    """

    with pytest.raises(ValueError):
        RAGLLMJudge._parse_response(response)


def test_evaluate_calls_gateway():
    gateway = FakeGateway(
        """
        {
            "answer_relevance": 0.9,
            "faithfulness": 0.8,
            "correctness": 0.7,
            "reasoning": "Good answer."
        }
        """
    )

    judge = RAGLLMJudge(
        gateway=gateway,
    )

    result = judge.evaluate(
        question="What is RAG?",
        answer="RAG retrieves relevant information.",
        context=["RAG retrieves information."],
        expected_answer="Retrieval augmented generation.",
    )

    assert result.answer_relevance == 0.9
    assert result.faithfulness == 0.8
    assert result.correctness == 0.7
    assert result.reasoning == "Good answer."

    assert len(gateway.calls) == 1


def test_evaluate_passes_expected_model():
    gateway = FakeGateway(
        """
        {
            "answer_relevance": 0.9,
            "faithfulness": 0.9,
            "correctness": 0.9
        }
        """
    )

    judge = RAGLLMJudge(
        gateway=gateway,
        provider="ollama",
        model="qwen3:4b",
    )

    judge.evaluate(
        question="Question",
        answer="Answer",
        context=["Context"],
        expected_answer="Expected",
    )

    call = gateway.calls[0]

    assert call["provider"] == "ollama"
    assert call["model"] == "qwen3:4b"
    assert call["think"] is False
    assert call["temperature"] == 0.0
    assert call["num_predict"] == 500
    assert call["format"] == "json"