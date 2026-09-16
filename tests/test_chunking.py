import pytest

from app.rag.chunking.fixed import FixedChunkingStrategy
from app.rag.chunking.models import ChunkingConfig
from app.rag.models import Document
from app.rag.chunking.recursive import RecursiveChunkingStrategy

@pytest.fixture
def document() -> Document:
    return Document(
        document_id="doc-123",
        filename="test.txt",
        content=(
            "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
            "abcdefghijklmnopqrstuvwxyz"
        ),
        content_type="text/plain",
    )


def test_default_config():
    config = ChunkingConfig()

    assert config.strategy == "recursive"
    assert config.chunk_size == 500
    assert config.chunk_overlap == 50


def test_fixed_chunking(document):
    config = ChunkingConfig(
        strategy="fixed",
        chunk_size=20,
        chunk_overlap=5,
    )

    result = FixedChunkingStrategy().chunk(
        document,
        config,
    )

    assert result.strategy == "fixed"
    assert result.count > 1

    for chunk in result.chunks:
        assert chunk.document_id == document.document_id
        assert chunk.content
        assert chunk.chunk_id.startswith(
            "doc-123-chunk-"
        )


def test_fixed_chunking_preserves_order(document):
    config = ChunkingConfig(
        strategy="fixed",
        chunk_size=20,
        chunk_overlap=5,
    )

    result = FixedChunkingStrategy().chunk(
        document,
        config,
    )

    indexes = [
        chunk.chunk_index
        for chunk in result.chunks
    ]

    assert indexes == list(range(result.count))


def test_invalid_strategy():
    with pytest.raises(
        ValueError,
        match="Unsupported chunking strategy",
    ):
        ChunkingConfig(strategy="invalid")


def test_invalid_chunk_size():
    with pytest.raises(
        ValueError,
        match="chunk_size",
    ):
        ChunkingConfig(chunk_size=0)


def test_overlap_must_be_smaller_than_chunk_size():
    with pytest.raises(
        ValueError,
        match="smaller than chunk_size",
    ):
        ChunkingConfig(
            chunk_size=100,
            chunk_overlap=100,
        )


def test_invalid_similarity_threshold():
    with pytest.raises(
        ValueError,
        match="similarity_threshold",
    ):
        ChunkingConfig(
            similarity_threshold=1.5
        )


def test_empty_document_is_rejected():
    with pytest.raises(
        ValueError,
        match="content cannot be empty",
    ):
        Document(
            document_id="empty",
            filename="empty.txt",
            content="",
            content_type="text/plain",
        )
        
def test_recursive_chunking_preserves_paragraph_boundaries():
    document = Document(
        document_id="doc-recursive",
        filename="test.txt",
        content=(
            "First paragraph contains information "
            "about model routing.\n\n"
            "Second paragraph contains information "
            "about evaluation.\n\n"
            "Third paragraph contains information "
            "about red teaming."
        ),
        content_type="text/plain",
    )

    config = ChunkingConfig(
        strategy="recursive",
        chunk_size=100,
    )

    result = RecursiveChunkingStrategy().chunk(
        document,
        config,
    )

    assert result.strategy == "recursive"
    assert result.count >= 2

    for chunk in result.chunks:
        assert chunk.content
        assert chunk.document_id == "doc-recursive"


def test_recursive_chunking_keeps_small_document_together():
    document = Document(
        document_id="small-doc",
        filename="small.txt",
        content="A short document.",
        content_type="text/plain",
    )

    config = ChunkingConfig(
        strategy="recursive",
        chunk_size=100,
    )

    result = RecursiveChunkingStrategy().chunk(
        document,
        config,
    )

    assert result.count == 1
    assert result.chunks[0].content == (
        "A short document."
    )


def test_recursive_chunking_splits_long_text():
    document = Document(
        document_id="long-doc",
        filename="long.txt",
        content=(
            "Paragraph one. " * 20
            + "\n\n"
            + "Paragraph two. " * 20
        ),
        content_type="text/plain",
    )

    config = ChunkingConfig(
        strategy="recursive",
        chunk_size=100,
    )

    result = RecursiveChunkingStrategy().chunk(
        document,
        config,
    )

    assert result.count > 1

    for chunk in result.chunks:
        assert len(chunk.content) <= 100


def test_recursive_chunk_ids_are_sequential():
    document = Document(
        document_id="ordered-doc",
        filename="ordered.txt",
        content=(
            "First section.\n\n"
            "Second section.\n\n"
            "Third section."
        ),
        content_type="text/plain",
    )

    config = ChunkingConfig(
        strategy="recursive",
        chunk_size=20,
        chunk_overlap=0,
    )

    result = RecursiveChunkingStrategy().chunk(
        document,
        config,
    )

    indexes = [
        chunk.chunk_index
        for chunk in result.chunks
    ]

    assert indexes == list(range(result.count))