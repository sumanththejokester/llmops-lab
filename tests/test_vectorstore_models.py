import pytest

from app.rag.models import DocumentChunk
from app.rag.vectorstore.models import (
    VectorRecord,
    VectorSearchResult,
)


@pytest.fixture
def chunk() -> DocumentChunk:
    return DocumentChunk(
        chunk_id="chunk-1",
        document_id="doc-1",
        content="Employees must use MFA.",
        chunk_index=0,
    )


def test_vector_record_creation(
    chunk: DocumentChunk,
) -> None:
    record = VectorRecord(
        record_id="record-1",
        chunk=chunk,
        embedding=[0.1, 0.2, 0.3],
    )

    assert record.record_id == "record-1"
    assert record.chunk == chunk
    assert record.embedding == [0.1, 0.2, 0.3]


def test_vector_record_rejects_empty_id(
    chunk: DocumentChunk,
) -> None:
    with pytest.raises(ValueError, match="record_id"):
        VectorRecord(
            record_id="",
            chunk=chunk,
            embedding=[0.1, 0.2],
        )


def test_vector_record_rejects_empty_embedding(
    chunk: DocumentChunk,
) -> None:
    with pytest.raises(ValueError, match="embedding"):
        VectorRecord(
            record_id="record-1",
            chunk=chunk,
            embedding=[],
        )


def test_vector_record_rejects_non_numeric_embedding(
    chunk: DocumentChunk,
) -> None:
    with pytest.raises(TypeError, match="numeric"):
        VectorRecord(
            record_id="record-1",
            chunk=chunk,
            embedding=[0.1, "bad"],
        )


def test_search_result_creation(
    chunk: DocumentChunk,
) -> None:
    record = VectorRecord(
        record_id="record-1",
        chunk=chunk,
        embedding=[0.1, 0.2],
    )

    result = VectorSearchResult(
        record=record,
        score=0.95,
        rank=1,
    )

    assert result.record == record
    assert result.score == 0.95
    assert result.rank == 1


def test_search_result_rejects_invalid_rank(
    chunk: DocumentChunk,
) -> None:
    record = VectorRecord(
        record_id="record-1",
        chunk=chunk,
        embedding=[0.1, 0.2],
    )

    with pytest.raises(ValueError, match="rank"):
        VectorSearchResult(
            record=record,
            score=0.95,
            rank=0,
        )