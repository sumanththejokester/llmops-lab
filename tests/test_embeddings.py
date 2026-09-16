import pytest

from app.rag.embeddings.models import EmbeddingResult
from app.rag.embeddings.sentence_transformer import (
    SentenceTransformerProvider,
)


@pytest.fixture(scope="module")
def provider():
    return SentenceTransformerProvider()


def test_embedding_result():
    result = EmbeddingResult(
        text="hello",
        embedding=[0.1, 0.2, 0.3],
        model_name="test-model",
    )

    assert result.text == "hello"
    assert result.model_name == "test-model"
    assert result.dimensions == 3


def test_embedding(provider):
    embedding = provider.embed(
        "This is a test sentence."
    )

    assert isinstance(embedding, list)
    assert len(embedding) == provider.dimensions
    assert len(embedding) > 0


def test_embedding_is_normalized(provider):
    embedding = provider.embed(
        "This is a test sentence."
    )

    magnitude = sum(
        value * value
        for value in embedding
    ) ** 0.5

    assert magnitude == pytest.approx(
        1.0,
        abs=0.01,
    )


def test_batch_embedding(provider):
    texts = [
        "The company develops AI models.",
        "The company builds machine learning systems.",
        "The weather is sunny today.",
    ]

    embeddings = provider.embed_batch(texts)

    assert len(embeddings) == len(texts)

    for embedding in embeddings:
        assert len(embedding) == provider.dimensions


def test_empty_text_rejected(provider):
    with pytest.raises(
        ValueError,
        match="text cannot be empty",
    ):
        provider.embed("")


def test_empty_batch_rejected(provider):
    with pytest.raises(
        ValueError,
        match="texts cannot be empty",
    ):
        provider.embed_batch([])


def test_batch_empty_text_rejected(provider):
    with pytest.raises(
        ValueError,
        match="texts cannot contain empty strings",
    ):
        provider.embed_batch(
            ["valid text", ""]
        )