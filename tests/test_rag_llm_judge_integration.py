import pytest

from app.models.gateway import ModelGateway
from app.rag_evaluation.llm_judge import RAGLLMJudge


@pytest.mark.integration
def test_qwen3_rag_llm_judge():
    gateway = ModelGateway()

    judge = RAGLLMJudge(
        gateway=gateway,
        provider="ollama",
        model="qwen3:4b",
        temperature=0.0,
        max_tokens=500,
    )

    result = judge.evaluate(
        question="What is retrieval augmented generation?",
        answer=(
            "Retrieval augmented generation retrieves relevant "
            "information and uses it to help generate an answer."
        ),
        context=[
            (
                "Retrieval augmented generation (RAG) combines "
                "information retrieval with text generation. "
                "A retrieval system finds relevant information "
                "from a knowledge source, and the language model "
                "uses that information when generating an answer."
            )
        ],
        expected_answer=(
            "RAG combines information retrieval with text generation "
            "by providing retrieved information to the language model."
        ),
    )

    print("\n=== RAG LLM JUDGE ===")
    print("Answer relevance:", result.answer_relevance)
    print("Faithfulness:", result.faithfulness)
    print("Correctness:", result.correctness)
    print("Reasoning:", result.reasoning)
    print("Raw response:", result.raw_response)

    assert 0.0 <= result.answer_relevance <= 1.0
    assert 0.0 <= result.faithfulness <= 1.0
    assert 0.0 <= result.correctness <= 1.0

    assert result.answer_relevance >= 0.5
    assert result.faithfulness >= 0.5
    assert result.correctness >= 0.5

    assert result.raw_response