from app.rag.models import DocumentChunk
from app.rag.retrieval.bm25 import BM25RetrievalEngine
from app.rag.retrieval.models import RetrievalConfig


def create_chunks() -> list[DocumentChunk]:
    return [
        DocumentChunk(
            chunk_id="python-1",
            document_id="doc-1",
            content=(
                "Python is used for machine learning "
                "and artificial intelligence."
            ),
            chunk_index=0,
        ),
        DocumentChunk(
            chunk_id="python-2",
            document_id="doc-1",
            content=(
                "Python provides libraries for data science "
                "and machine learning."
            ),
            chunk_index=1,
        ),
        DocumentChunk(
            chunk_id="finance-1",
            document_id="doc-1",
            content=(
                "The finance team prepares monthly revenue "
                "and expense reports."
            ),
            chunk_index=2,
        ),
    ]


def test_bm25_returns_keyword_relevant_chunks():
    engine = BM25RetrievalEngine(create_chunks())

    result = engine.retrieve(
        "Python machine learning",
        RetrievalConfig(top_k=2),
    )

    assert result.count == 2

    retrieved_ids = [
        chunk.chunk_id
        for chunk in result.chunks
    ]

    assert retrieved_ids[0] in {"python-1", "python-2"}
    assert "finance-1" not in retrieved_ids


def test_bm25_respects_top_k():
    engine = BM25RetrievalEngine(create_chunks())

    result = engine.retrieve(
        "Python",
        RetrievalConfig(top_k=1),
    )

    assert result.count == 1


def test_bm25_scores_are_descending():
    engine = BM25RetrievalEngine(create_chunks())

    result = engine.retrieve(
        "Python machine learning",
        RetrievalConfig(top_k=3),
    )

    assert result.scores == sorted(
        result.scores,
        reverse=True,
    )


def test_bm25_returns_metadata():
    engine = BM25RetrievalEngine(create_chunks())

    result = engine.retrieve(
        "Python",
        RetrievalConfig(top_k=2),
    )

    assert result.metadata["retrieval_strategy"] == "bm25"
    assert result.metadata["top_k"] == 2


def test_bm25_rejects_empty_query():
    engine = BM25RetrievalEngine(create_chunks())

    try:
        engine.retrieve("")
    except ValueError as exc:
        assert str(exc) == "query cannot be empty."
    else:
        raise AssertionError("Expected ValueError")


def test_bm25_rejects_non_string_query():
    engine = BM25RetrievalEngine(create_chunks())

    try:
        engine.retrieve(None)
    except TypeError as exc:
        assert str(exc) == "query must be a string."
    else:
        raise AssertionError("Expected TypeError")
    
def test_set_chunks_replaces_indexed_chunks():
    first_chunk = DocumentChunk(
        chunk_id="chunk-1",
        document_id="doc-1",
        content="The company provides health insurance.",
        chunk_index=0,
        start_char=0,
        end_char=39,
    )

    second_chunk = DocumentChunk(
        chunk_id="chunk-2",
        document_id="doc-1",
        content="The company provides professional development.",
        chunk_index=0,
        start_char=0,
        end_char=47,
    )

    engine = BM25RetrievalEngine([first_chunk])

    engine.set_chunks([second_chunk])

    result = engine.retrieve("professional development")

    assert result.chunks[0].chunk_id == "chunk-2"