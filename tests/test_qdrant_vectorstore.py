from qdrant_client import QdrantClient

from app.rag.models import DocumentChunk
from app.rag.vectorstore.models import VectorRecord
from app.rag.vectorstore.qdrant import QdrantVectorStore


def record(chunk_id: str, document_id: str, vector: list[float]) -> VectorRecord:
    chunk = DocumentChunk(chunk_id, document_id, f"content {chunk_id}", 0)
    return VectorRecord(chunk_id, chunk, vector, {"embedding_version": "v1"})


def test_qdrant_local_search_filters_documents_and_supports_exact_mode():
    store = QdrantVectorStore(client=QdrantClient(location=":memory:"), collection_name="chunks")
    store.add([record("a", "doc-a", [1.0, 0.0]), record("b", "doc-b", [0.0, 1.0])])
    store.set_scope("doc-a")
    assert [item.record.record_id for item in store.search([1.0, 0.0], exact=True)] == ["a"]
    assert store.count_for_document("doc-b") == 1
    store.delete_document("doc-a")
    assert store.count_for_document("doc-a") == 0
