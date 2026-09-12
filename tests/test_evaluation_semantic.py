from app.evaluation.embedding import EmbeddingProvider
from app.evaluation.semantic import (
    EmbeddingSimilarityEvaluator,
)


class FakeEmbeddingProvider(EmbeddingProvider):

    def __init__(self):
        self.model_name = "fake-model"

    def embed(
        self,
        texts: list[str],
    ) -> list[list[float]]:

        embeddings = []

        for text in texts:
            if text == "Paris":
                embeddings.append([1.0, 0.0])

            elif text == "London":
                embeddings.append([0.0, 1.0])

            else:
                embeddings.append([1.0, 1.0])

        return embeddings


def test_embedding_similarity_identical_meaning():
    evaluator = EmbeddingSimilarityEvaluator(
        embedding_provider=FakeEmbeddingProvider()
    )

    result = evaluator.evaluate(
        input_text="What is the capital of France?",
        output="Paris",
        expected_output="Paris",
    )

    assert result.name == "embedding_similarity"
    assert result.score == 1.0
    assert result.metadata["embedding_model"] == "fake-model"


def test_embedding_similarity_different_meaning():
    evaluator = EmbeddingSimilarityEvaluator(
        embedding_provider=FakeEmbeddingProvider()
    )

    result = evaluator.evaluate(
        input_text="What is the capital of France?",
        output="London",
        expected_output="Paris",
    )

    assert result.name == "embedding_similarity"
    assert result.score == 0.0


def test_embedding_similarity_requires_expected_output():
    evaluator = EmbeddingSimilarityEvaluator(
        embedding_provider=FakeEmbeddingProvider()
    )

    try:
        evaluator.evaluate(
            input_text="Question",
            output="Answer",
        )
    except ValueError as exc:
        assert "expected_output is required" in str(exc)
    else:
        raise AssertionError(
            "Expected ValueError"
        )