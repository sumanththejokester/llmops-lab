from app.rag.models import DocumentChunk
from app.rag.retrieval.bm25 import BM25RetrievalEngine
from app.rag.retrieval.models import RetrievalConfig
from app.rag.retrieval.hybrid import HybridRetrievalEngine
from unittest.mock import Mock

class FakeDenseRetrievalEngine:
    def __init__(self, chunks: list[DocumentChunk]) -> None:
        self._chunks = chunks

    def retrieve(self, query, config=None):
        config = config or RetrievalConfig()

        return type(
            "FakeRetrievalResult",
            (),
            {
                "query": query,
                "chunks": self._chunks[: config.top_k],
                "scores": [
                    0.9,
                    0.8,
                    0.7,
                ][: config.top_k],
                "count": min(
                    len(self._chunks),
                    config.top_k,
                ),
            },
        )()


def create_chunks():
    return [
        DocumentChunk(
            chunk_id="a",
            document_id="doc-1",
            content="Python machine learning",
            chunk_index=0,
        ),
        DocumentChunk(
            chunk_id="b",
            document_id="doc-1",
            content="Python data science",
            chunk_index=1,
        ),
        DocumentChunk(
            chunk_id="c",
            document_id="doc-1",
            content="Finance revenue reports",
            chunk_index=2,
        ),
    ]


def test_hybrid_combines_results():
    chunks = create_chunks()

    dense = FakeDenseRetrievalEngine(chunks)
    bm25 = BM25RetrievalEngine(chunks)

    engine = HybridRetrievalEngine(
        dense_engine=dense,
        bm25_engine=bm25,
    )

    result = engine.retrieve(
        "Python machine learning",
        RetrievalConfig(top_k=2),
    )

    assert result.count == 2

    retrieved_ids = [
        chunk.chunk_id
        for chunk in result.chunks
    ]

    assert "a" in retrieved_ids
    assert result.metadata["retrieval_strategy"] == "hybrid_rrf"


def test_hybrid_respects_top_k():
    chunks = create_chunks()

    engine = HybridRetrievalEngine(
        dense_engine=FakeDenseRetrievalEngine(chunks),
        bm25_engine=BM25RetrievalEngine(chunks),
    )

    result = engine.retrieve(
        "Python",
        RetrievalConfig(top_k=1),
    )

    assert result.count == 1


def test_hybrid_scores_are_descending():
    chunks = create_chunks()

    engine = HybridRetrievalEngine(
        dense_engine=FakeDenseRetrievalEngine(chunks),
        bm25_engine=BM25RetrievalEngine(chunks),
    )

    result = engine.retrieve(
        "Python",
        RetrievalConfig(top_k=3),
    )

    assert result.scores == sorted(
        result.scores,
        reverse=True,
    )


def test_hybrid_metadata():
    chunks = create_chunks()

    engine = HybridRetrievalEngine(
        dense_engine=FakeDenseRetrievalEngine(chunks),
        bm25_engine=BM25RetrievalEngine(chunks),
        rrf_k=60,
    )

    result = engine.retrieve(
        "Python",
        RetrievalConfig(top_k=3),
    )

    assert result.metadata["retrieval_strategy"] == "hybrid_rrf"
    assert result.metadata["rrf_k"] == 60
    assert result.metadata["dense_strategy"] == "dense"
    assert result.metadata["keyword_strategy"] == "bm25"


def test_hybrid_rejects_empty_query():
    chunks = create_chunks()

    engine = HybridRetrievalEngine(
        dense_engine=FakeDenseRetrievalEngine(chunks),
        bm25_engine=BM25RetrievalEngine(chunks),
    )

    try:
        engine.retrieve("")
    except ValueError as exc:
        assert str(exc) == "query cannot be empty."
    else:
        raise AssertionError("Expected ValueError")


def test_hybrid_rejects_non_string_query():
    chunks = create_chunks()

    engine = HybridRetrievalEngine(
        dense_engine=FakeDenseRetrievalEngine(chunks),
        bm25_engine=BM25RetrievalEngine(chunks),
    )

    try:
        engine.retrieve(None)
    except TypeError as exc:
        assert str(exc) == "query must be a string."
    else:
        raise AssertionError("Expected TypeError")
    
def test_hybrid_set_chunks_updates_bm25():
    chunks = create_chunks()

    dense_engine = Mock()
    bm25_engine = Mock()

    engine = HybridRetrievalEngine(
        dense_engine=dense_engine,
        bm25_engine=bm25_engine,
    )

    engine.set_chunks(chunks)

    bm25_engine.set_chunks.assert_called_once_with(chunks)