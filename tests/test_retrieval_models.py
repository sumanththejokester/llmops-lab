import pytest

from app.rag.retrieval.models import RetrievalConfig, RetrievalResult
from app.rag.models import DocumentChunk


def test_default_retrieval_config() -> None:
    config = RetrievalConfig()

    assert config.top_k == 5
    assert config.similarity_threshold is None


def test_custom_retrieval_config() -> None:
    config = RetrievalConfig(
        top_k=10,
        similarity_threshold=0.75,
    )

    assert config.top_k == 10
    assert config.similarity_threshold == 0.75


def test_retrieval_config_rejects_invalid_top_k() -> None:
    with pytest.raises(ValueError, match="top_k"):
        RetrievalConfig(top_k=0)


def test_retrieval_config_rejects_invalid_threshold() -> None:
    with pytest.raises(
        ValueError,
        match="similarity_threshold",
    ):
        RetrievalConfig(similarity_threshold=1.5)


def test_retrieval_result() -> None:
    chunks = [
        DocumentChunk(
            chunk_id="chunk-1",
            document_id="doc-1",
            content="Python programming",
            chunk_index=0,
        ),
        DocumentChunk(
            chunk_id="chunk-2",
            document_id="doc-1",
            content="Machine learning",
            chunk_index=1,
        ),
    ]

    result = RetrievalResult(
        query="What is Python?",
        chunks=chunks,
        scores=[0.95, 0.72],
    )

    assert result.query == "What is Python?"
    assert result.count == 2
    assert result.scores == [0.95, 0.72]


def test_empty_retrieval_result() -> None:
    result = RetrievalResult(
        query="Unknown topic",
        chunks=[],
        scores=[],
    )

    assert result.count == 0