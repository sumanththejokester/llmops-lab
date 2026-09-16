import pytest

from app.rag.models import DocumentChunk
from app.rag.reranking.models import (
    RerankedChunk,
    RerankingConfig,
    RerankingResult,
)


def create_chunk() -> DocumentChunk:
    return DocumentChunk(
        chunk_id="chunk-1",
        document_id="doc-1",
        content="Python is used for machine learning.",
        chunk_index=0,
    )


def test_reranking_config_defaults():
    config = RerankingConfig()

    assert config.top_k == 3
    assert config.score_threshold is None
    assert config.threshold_enabled is False


def test_reranking_config_custom_values():
    config = RerankingConfig(
        top_k=5,
        score_threshold=0.5,
    )

    assert config.top_k == 5
    assert config.score_threshold == 0.5
    assert config.threshold_enabled is True


def test_reranking_config_rejects_invalid_top_k():
    with pytest.raises(ValueError):
        RerankingConfig(top_k=0)


def test_reranking_config_rejects_invalid_threshold():
    with pytest.raises(TypeError):
        RerankingConfig(score_threshold="high")


def test_reranked_chunk():
    reranked = RerankedChunk(
        chunk=create_chunk(),
        score=0.95,
        rank=1,
    )

    assert reranked.chunk.chunk_id == "chunk-1"
    assert reranked.score == 0.95
    assert reranked.rank == 1


def test_reranked_chunk_rejects_invalid_rank():
    with pytest.raises(ValueError):
        RerankedChunk(
            chunk=create_chunk(),
            score=0.95,
            rank=0,
        )


def test_reranking_result():
    reranked = RerankedChunk(
        chunk=create_chunk(),
        score=0.95,
        rank=1,
    )

    result = RerankingResult(
        query="How is Python used?",
        chunks=[reranked],
    )

    assert result.query == "How is Python used?"
    assert result.count == 1


def test_reranking_result_empty():
    result = RerankingResult(
        query="test",
        chunks=[],
    )

    assert result.count == 0