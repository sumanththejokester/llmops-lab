import pytest

from app.rag.chunking.models import ChunkingConfig
from app.rag.chunking.semantic import SemanticChunkingStrategy
from app.rag.embeddings.provider import EmbeddingProvider
from app.rag.models import Document


class FakeEmbeddingProvider(EmbeddingProvider):
    """
    Deterministic embedding provider for unit tests.

    Texts containing the same topic get similar vectors.
    Different topics get orthogonal vectors.
    """

    @property
    def model_name(self) -> str:
        return "fake-embedding-model"

    @property
    def dimensions(self) -> int:
        return 2

    def embed(self, text: str) -> list[float]:
        return self._vector_for(text)

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return [self._vector_for(text) for text in texts]

    @staticmethod
    def _vector_for(text: str) -> list[float]:
        if "security" in text.lower():
            return [1.0, 0.0]

        if "finance" in text.lower():
            return [0.0, 1.0]

        return [1.0, 0.0]


@pytest.fixture
def document() -> Document:
    return Document(
        document_id="doc-1",
        filename="test.txt",
        content=(
            "Security policy requires employees to use MFA. "
            "Security audits happen every quarter. "
            "Finance reports are published every month. "
            "Finance teams review the reports."
        ),
        content_type="text/plain",
    )


@pytest.fixture
def strategy() -> SemanticChunkingStrategy:
    return SemanticChunkingStrategy(FakeEmbeddingProvider())


def test_splits_text_into_semantic_chunks(
    strategy: SemanticChunkingStrategy,
    document: Document,
) -> None:
    config = ChunkingConfig(
        strategy="semantic",
        chunk_size=500,
        chunk_overlap=0,
        similarity_threshold=0.75,
        min_chunk_size=20,
    )

    result = strategy.chunk(document, config)

    assert result.strategy == "semantic"
    assert result.count == 2

    assert "Security policy" in result.chunks[0].content
    assert "Security audits" in result.chunks[0].content

    assert "Finance reports" in result.chunks[1].content
    assert "Finance teams" in result.chunks[1].content


def test_records_similarity_scores(
    strategy: SemanticChunkingStrategy,
    document: Document,
) -> None:
    config = ChunkingConfig(
        strategy="semantic",
        chunk_size=500,
        chunk_overlap=0,
        similarity_threshold=0.75,
        min_chunk_size=20,
    )

    result = strategy.chunk(document, config)

    similarities = result.metadata["similarity_scores"]

    assert len(similarities) == 3
    assert similarities[0] == pytest.approx(1.0)
    assert similarities[1] == pytest.approx(0.0)
    assert similarities[2] == pytest.approx(1.0)


def test_records_semantic_boundaries(
    strategy: SemanticChunkingStrategy,
    document: Document,
) -> None:
    config = ChunkingConfig(
        strategy="semantic",
        chunk_size=500,
        chunk_overlap=0,
        similarity_threshold=0.75,
        min_chunk_size=20,
    )

    result = strategy.chunk(document, config)

    assert result.metadata["semantic_boundaries"] == [2]


def test_preserves_document_identity_and_offsets(
    strategy: SemanticChunkingStrategy,
    document: Document,
) -> None:
    config = ChunkingConfig(
        strategy="semantic",
        chunk_size=500,
        chunk_overlap=0,
        similarity_threshold=0.75,
        min_chunk_size=20,
    )

    result = strategy.chunk(document, config)

    for chunk in result.chunks:
        assert chunk.document_id == document.document_id
        assert chunk.start_char is not None
        assert chunk.end_char is not None
        assert chunk.start_char < chunk.end_char


def test_respects_max_chunk_size(
    strategy: SemanticChunkingStrategy,
) -> None:
    document = Document(
        document_id="doc-2",
        filename="long.txt",
        content=(
            "Security policy requires MFA. "
            "Security audits happen quarterly. "
            "Security training happens annually."
        ),
        content_type="text/plain",
    )

    config = ChunkingConfig(
        strategy="semantic",
        chunk_size=50,
        chunk_overlap=0,
        similarity_threshold=0.1,
        min_chunk_size=10,
    )

    result = strategy.chunk(document, config)

    assert result.count >= 2


def test_single_unit_has_no_similarity_scores(
    strategy: SemanticChunkingStrategy,
) -> None:
    document = Document(
        document_id="doc-3",
        filename="single.txt",
        content="This is one sentence.",
        content_type="text/plain",
    )

    config = ChunkingConfig(
        strategy="semantic",
        chunk_size=500,
        chunk_overlap=0,
        similarity_threshold=0.75,
        min_chunk_size=10,
    )

    result = strategy.chunk(document, config)

    assert result.count == 1
    assert result.metadata["unit_count"] == 1
    assert result.metadata["similarity_scores"] == []