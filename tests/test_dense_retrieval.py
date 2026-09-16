import pytest

from app.rag.embeddings.provider import EmbeddingProvider
from app.rag.models import DocumentChunk
from app.rag.retrieval.dense import DenseRetrievalEngine
from app.rag.retrieval.models import RetrievalConfig
from app.rag.vectorstore.in_memory import InMemoryVectorStore
from app.rag.vectorstore.indexer import VectorIndexer


class FakeEmbeddingProvider(EmbeddingProvider):

    @property
    def model_name(self) -> str:
        return "fake-model"

    @property
    def dimensions(self) -> int:
        return 2

    def embed(self, text: str) -> list[float]:
        if "python" in text.lower():
            return [1.0, 0.0]

        return [0.0, 1.0]

    def embed_batch(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        return [
            self.embed(text)
            for text in texts
        ]


@pytest.fixture
def retrieval_engine() -> DenseRetrievalEngine:
    provider = FakeEmbeddingProvider()
    store = InMemoryVectorStore()

    indexer = VectorIndexer(
        embedding_provider=provider,
        vector_store=store,
    )

    chunks = [
        DocumentChunk(
            chunk_id="python-1",
            document_id="doc-1",
            content="Python programming language",
            chunk_index=0,
        ),
        DocumentChunk(
            chunk_id="python-2",
            document_id="doc-1",
            content="Python web development",
            chunk_index=1,
        ),
        DocumentChunk(
            chunk_id="finance-1",
            document_id="doc-1",
            content="Monthly financial reports",
            chunk_index=2,
        ),
    ]

    indexer.index_chunks(chunks)

    return DenseRetrievalEngine(
        embedding_provider=provider,
        vector_store=store,
    )


def test_dense_retrieval_returns_relevant_chunks(
    retrieval_engine: DenseRetrievalEngine,
) -> None:
    result = retrieval_engine.retrieve(
        "How is Python used?",
    )

    assert result.query == "How is Python used?"
    assert result.count == 3

    assert result.chunks[0].chunk_id == "python-1"
    assert result.chunks[1].chunk_id == "python-2"


def test_dense_retrieval_respects_top_k(
    retrieval_engine: DenseRetrievalEngine,
) -> None:
    result = retrieval_engine.retrieve(
        "How is Python used?",
        RetrievalConfig(top_k=2),
    )

    assert result.count == 2


def test_dense_retrieval_applies_threshold(
    retrieval_engine: DenseRetrievalEngine,
) -> None:
    result = retrieval_engine.retrieve(
        "How is Python used?",
        RetrievalConfig(
            top_k=3,
            similarity_threshold=0.99,
        ),
    )

    assert result.count == 2

    assert all(
        score >= 0.99
        for score in result.scores
    )


def test_dense_retrieval_records_metadata(
    retrieval_engine: DenseRetrievalEngine,
) -> None:
    result = retrieval_engine.retrieve(
        "How is Python used?",
    )

    assert result.metadata["retrieval_strategy"] == "dense"
    assert result.metadata["embedding_model"] == "fake-model"
    assert result.metadata["top_k"] == 5


def test_rejects_empty_query(
    retrieval_engine: DenseRetrievalEngine,
) -> None:
    with pytest.raises(
        ValueError,
        match="query",
    ):
        retrieval_engine.retrieve("")


def test_rejects_non_string_query(
    retrieval_engine: DenseRetrievalEngine,
) -> None:
    with pytest.raises(
        TypeError,
        match="query",
    ):
        retrieval_engine.retrieve(None)  # type: ignore[arg-type]