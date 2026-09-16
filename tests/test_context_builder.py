import pytest

from app.rag.context.builder import DefaultContextBuilder
from app.rag.context.models import ContextResult
from app.rag.models import DocumentChunk
from app.rag.reranking.models import (
    RerankedChunk,
    RerankingResult,
)


def make_reranking_result() -> RerankingResult:
    chunks = [
        RerankedChunk(
            chunk=DocumentChunk(
                chunk_id="chunk-1",
                document_id="doc-1",
                content="First important piece of information.",
                chunk_index=0,
            ),
            score=0.95,
            rank=1,
        ),
        RerankedChunk(
            chunk=DocumentChunk(
                chunk_id="chunk-2",
                document_id="doc-1",
                content="Second important piece of information.",
                chunk_index=1,
            ),
            score=0.85,
            rank=2,
        ),
        RerankedChunk(
            chunk=DocumentChunk(
                chunk_id="chunk-3",
                document_id="doc-1",
                content="Third important piece of information.",
                chunk_index=2,
            ),
            score=0.75,
            rank=3,
        ),
    ]

    return RerankingResult(
        query="What is important?",
        chunks=chunks,
    )


def test_builder_returns_context_result():
    builder = DefaultContextBuilder()

    result = builder.build(make_reranking_result())

    assert isinstance(result, ContextResult)


def test_builder_preserves_reranker_order():
    builder = DefaultContextBuilder()

    result = builder.build(make_reranking_result())

    assert [item.chunk_id for item in result.items] == [
        "chunk-1",
        "chunk-2",
        "chunk-3",
    ]


def test_builder_creates_context_text():
    builder = DefaultContextBuilder()

    result = builder.build(make_reranking_result())

    assert "First important piece" in result.text
    assert "Second important piece" in result.text
    assert "Third important piece" in result.text


def test_builder_tracks_total_characters():
    builder = DefaultContextBuilder()

    result = builder.build(make_reranking_result())

    assert result.total_characters == len(result.text)


def test_builder_respects_character_budget():
    builder = DefaultContextBuilder(max_characters=80)

    result = builder.build(make_reranking_result())

    assert result.total_characters <= 80
    assert result.count < 3


def test_builder_includes_scores_and_ranks():
    builder = DefaultContextBuilder()

    result = builder.build(make_reranking_result())

    assert result.items[0].score == 0.95
    assert result.items[0].rank == 1


def test_builder_preserves_chunk_metadata():
    reranking_result = make_reranking_result()

    reranking_result.chunks[0].chunk.metadata["source"] = "test.pdf"

    builder = DefaultContextBuilder()

    result = builder.build(reranking_result)

    assert result.items[0].metadata["source"] == "test.pdf"


def test_builder_empty_result():
    reranking_result = RerankingResult(
        query="What is important?",
        chunks=[],
    )

    builder = DefaultContextBuilder()

    result = builder.build(reranking_result)

    assert result.count == 0
    assert result.text == ""
    assert result.total_characters == 0


def test_invalid_character_budget():
    with pytest.raises(ValueError):
        DefaultContextBuilder(max_characters=0)


def test_invalid_separator():
    with pytest.raises(ValueError):
        DefaultContextBuilder(separator="")