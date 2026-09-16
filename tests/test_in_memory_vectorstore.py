import pytest

from app.rag.models import DocumentChunk
from app.rag.vectorstore.in_memory import InMemoryVectorStore
from app.rag.vectorstore.models import VectorRecord


def make_record(
    record_id: str,
    content: str,
    embedding: list[float],
) -> VectorRecord:
    chunk = DocumentChunk(
        chunk_id=f"{record_id}-chunk",
        document_id="doc-1",
        content=content,
        chunk_index=0,
    )

    return VectorRecord(
        record_id=record_id,
        chunk=chunk,
        embedding=embedding,
    )


@pytest.fixture
def store() -> InMemoryVectorStore:
    store = InMemoryVectorStore()

    store.add(
        [
            make_record(
                "record-1",
                "Python programming",
                [1.0, 0.0],
            ),
            make_record(
                "record-2",
                "Machine learning",
                [0.0, 1.0],
            ),
            make_record(
                "record-3",
                "Python development",
                [0.9, 0.1],
            ),
        ]
    )

    return store


def test_add_and_count(
    store: InMemoryVectorStore,
) -> None:
    assert store.count() == 3


def test_search_returns_most_similar_first(
    store: InMemoryVectorStore,
) -> None:
    results = store.search(
        query_embedding=[1.0, 0.0],
        top_k=3,
    )

    assert len(results) == 3

    assert results[0].record.record_id == "record-1"
    assert results[1].record.record_id == "record-3"
    assert results[2].record.record_id == "record-2"

    assert results[0].score > results[1].score
    assert results[1].score > results[2].score


def test_search_respects_top_k(
    store: InMemoryVectorStore,
) -> None:
    results = store.search(
        query_embedding=[1.0, 0.0],
        top_k=2,
    )

    assert len(results) == 2
    assert results[0].rank == 1
    assert results[1].rank == 2


def test_search_empty_store() -> None:
    store = InMemoryVectorStore()

    results = store.search(
        query_embedding=[1.0, 0.0],
    )

    assert results == []


def test_delete(
    store: InMemoryVectorStore,
) -> None:
    store.delete(["record-2"])

    assert store.count() == 2

    results = store.search(
        query_embedding=[0.0, 1.0],
        top_k=3,
    )

    assert all(
        result.record.record_id != "record-2"
        for result in results
    )


def test_clear(
    store: InMemoryVectorStore,
) -> None:
    store.clear()

    assert store.count() == 0


def test_rejects_empty_query(
    store: InMemoryVectorStore,
) -> None:
    with pytest.raises(
        ValueError,
        match="query_embedding",
    ):
        store.search([])


def test_rejects_invalid_top_k(
    store: InMemoryVectorStore,
) -> None:
    with pytest.raises(
        ValueError,
        match="top_k",
    ):
        store.search(
            query_embedding=[1.0, 0.0],
            top_k=0,
        )


def test_rejects_dimension_mismatch(
    store: InMemoryVectorStore,
) -> None:
    with pytest.raises(
        ValueError,
        match="dimensions",
    ):
        store.search(
            query_embedding=[1.0, 0.0, 0.5],
        )