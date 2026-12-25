from app.rag.models import Document, DocumentChunk
from app.rag.vectorstore.in_memory import InMemoryVectorStore
from app.rag.vectorstore.models import VectorRecord
from app.rag.vectorstore.reconciliation import VectorReconciler


class Repo:
    def __init__(self, chunks): self.chunks = chunks
    def get_chunks(self, document_id): return [c for c in self.chunks if c.document_id == document_id]


class Embedder:
    def embed(self, text): return [1.0, 0.0]


def test_repair_is_dry_run_by_default_and_scoped():
    chunk = DocumentChunk("d-c0", "d", "hello", 0)
    store = InMemoryVectorStore()
    reconciler = VectorReconciler(Repo([chunk]), store)
    plan = reconciler.repair("d")
    assert plan.dry_run and plan.repaired_missing == ("d-c0",)
    assert not store.contains("d-c0")
    try:
        reconciler.repair("d", embedding_provider=Embedder(), dry_run=False, confirm_scope="other")
    except PermissionError:
        pass
    else:
        raise AssertionError("repair must require matching scope confirmation")


def test_repair_rebuilds_missing_and_removes_only_stale_vectors():
    good = DocumentChunk("d-c0", "d", "hello", 0)
    stale = DocumentChunk("d-stale", "d", "old", 1)
    other = DocumentChunk("other-c0", "other", "keep", 0)
    store = InMemoryVectorStore()
    store.add([VectorRecord(stale.chunk_id, stale, [1.0, 0.0]), VectorRecord(other.chunk_id, other, [1.0, 0.0])])
    result = VectorReconciler(Repo([good]), store).repair("d", embedding_provider=Embedder(), dry_run=False, confirm_scope="d")
    assert result.success
    assert store.contains("d-c0") and not store.contains("d-stale") and store.contains("other-c0")
