import pytest

from app.rag.models import (
    Document,
    DocumentChunk,
    EmbeddedChunk,
    RetrievedChunk,
)


def test_document_creation():
    document = Document(
        document_id="doc-1",
        filename="example.txt",
        content="Hello RAG.",
        content_type="text/plain",
    )

    assert document.document_id == "doc-1"
    assert document.filename == "example.txt"
    assert document.content == "Hello RAG."
    assert document.content_type == "text/plain"


def test_document_rejects_empty_content():
    with pytest.raises(ValueError):
        Document(
            document_id="doc-1",
            filename="example.txt",
            content="   ",
            content_type="text/plain",
        )


def test_document_chunk_creation():
    chunk = DocumentChunk(
        chunk_id="chunk-1",
        document_id="doc-1",
        content="This is a chunk.",
        chunk_index=0,
        start_char=0,
        end_char=16,
    )

    assert chunk.chunk_id == "chunk-1"
    assert chunk.document_id == "doc-1"
    assert chunk.chunk_index == 0
    assert chunk.start_char == 0
    assert chunk.end_char == 16


def test_document_chunk_rejects_negative_index():
    with pytest.raises(ValueError):
        DocumentChunk(
            chunk_id="chunk-1",
            document_id="doc-1",
            content="This is a chunk.",
            chunk_index=-1,
        )


def test_embedded_chunk_creation():
    chunk = DocumentChunk(
        chunk_id="chunk-1",
        document_id="doc-1",
        content="This is a chunk.",
        chunk_index=0,
    )

    embedded = EmbeddedChunk(
        chunk=chunk,
        embedding=[0.1, 0.2, 0.3],
        embedding_model="test-embedding-model",
    )

    assert embedded.chunk == chunk
    assert embedded.embedding == [0.1, 0.2, 0.3]
    assert embedded.embedding_model == "test-embedding-model"


def test_embedded_chunk_rejects_empty_embedding():
    chunk = DocumentChunk(
        chunk_id="chunk-1",
        document_id="doc-1",
        content="This is a chunk.",
        chunk_index=0,
    )

    with pytest.raises(ValueError):
        EmbeddedChunk(
            chunk=chunk,
            embedding=[],
            embedding_model="test-model",
        )


def test_retrieved_chunk_creation():
    chunk = DocumentChunk(
        chunk_id="chunk-1",
        document_id="doc-1",
        content="Relevant information.",
        chunk_index=0,
    )

    result = RetrievedChunk(
        chunk=chunk,
        score=0.91,
        rank=1,
    )

    assert result.chunk == chunk
    assert result.score == 0.91
    assert result.rank == 1


def test_retrieved_chunk_rejects_invalid_rank():
    chunk = DocumentChunk(
        chunk_id="chunk-1",
        document_id="doc-1",
        content="Relevant information.",
        chunk_index=0,
    )

    with pytest.raises(ValueError):
        RetrievedChunk(
            chunk=chunk,
            score=0.91,
            rank=0,
        )