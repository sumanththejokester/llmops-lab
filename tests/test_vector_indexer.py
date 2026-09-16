from app.rag.embeddings.provider import EmbeddingProvider
from app.rag.models import DocumentChunk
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
        return [1.0, 0.0]

    def embed_batch(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        return [
            [1.0, 0.0]
            for _ in texts
        ]


def make_chunk(
    chunk_id: str,
    content: str,
    index: int,
) -> DocumentChunk:
    return DocumentChunk(
        chunk_id=chunk_id,
        document_id="doc-1",
        content=content,
        chunk_index=index,
    )


def test_index_chunks() -> None:
    provider = FakeEmbeddingProvider()
    store = InMemoryVectorStore()
    indexer = VectorIndexer(provider, store)

    chunks = [
        make_chunk(
            "chunk-1",
            "Python programming",
            0,
        ),
        make_chunk(
            "chunk-2",
            "Machine learning",
            1,
        ),
    ]

    indexed_count = indexer.index_chunks(chunks)

    assert indexed_count == 2
    assert store.count() == 2


def test_indexed_records_use_chunk_ids() -> None:
    provider = FakeEmbeddingProvider()
    store = InMemoryVectorStore()
    indexer = VectorIndexer(provider, store)

    chunks = [
        make_chunk(
            "chunk-abc",
            "Some content",
            0,
        ),
    ]

    indexer.index_chunks(chunks)

    results = store.search(
        query_embedding=[1.0, 0.0],
        top_k=1,
    )

    assert results[0].record.record_id == "chunk-abc"


def test_embedding_model_is_recorded() -> None:
    provider = FakeEmbeddingProvider()
    store = InMemoryVectorStore()
    indexer = VectorIndexer(provider, store)

    chunks = [
        make_chunk(
            "chunk-1",
            "Some content",
            0,
        ),
    ]

    indexer.index_chunks(chunks)

    results = store.search(
        query_embedding=[1.0, 0.0],
        top_k=1,
    )

    assert (
        results[0]
        .record
        .metadata["embedding_model"]
        == "fake-model"
    )


def test_rejects_empty_chunks() -> None:
    provider = FakeEmbeddingProvider()
    store = InMemoryVectorStore()
    indexer = VectorIndexer(provider, store)

    try:
        indexer.index_chunks([])
        assert False, "Expected ValueError"
    except ValueError as exc:
        assert "chunks" in str(exc)