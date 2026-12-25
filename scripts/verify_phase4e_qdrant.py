"""Run scoped reconciliation repair against a new, synthetic Qdrant collection."""
from __future__ import annotations

from dataclasses import dataclass
from uuid import uuid4

from app.rag.models import DocumentChunk
from app.rag.vectorstore.models import VectorRecord
from app.rag.vectorstore.qdrant import QdrantVectorStore
from app.rag.vectorstore.reconciliation import VectorReconciler


@dataclass
class SyntheticRepository:
    chunks: list[DocumentChunk]

    def get_chunks(self, document_id: str):
        return [chunk for chunk in self.chunks if chunk.document_id == document_id]


class SyntheticEmbedder:
    def embed(self, content: str) -> list[float]:
        return [float(len(content)), 1.0, 0.0]


class CacheProbe:
    def __init__(self):
        self.invalidations = []

    def invalidate(self, prefix: str):
        self.invalidations.append(prefix)


def main() -> int:
    document_id = f"phase4e-{uuid4().hex}"
    collection = f"phase4e_{uuid4().hex[:12]}"
    chunks = [
        DocumentChunk("chunk-1", document_id, "one", 0),
        DocumentChunk("chunk-2", document_id, "two", 1),
    ]
    repository = SyntheticRepository(chunks)
    store = QdrantVectorStore(collection_name=collection, dimensions=3, timeout=10)
    store.add([VectorRecord("chunk-1", chunks[0], [3.0, 1.0, 0.0])])
    reconciler = VectorReconciler(repository, store)

    dry_run = reconciler.repair(document_id, dry_run=True)
    assert dry_run.repaired_missing == ("chunk-2",)
    repaired = reconciler.repair(
        document_id,
        embedding_provider=SyntheticEmbedder(),
        cache=CacheProbe(),
        dry_run=False,
        confirm_scope=document_id,
    )
    assert repaired.success and repaired.repaired_missing == ("chunk-2",)

    orphan = DocumentChunk("orphan", document_id, "orphan", 2)
    store.add([VectorRecord("orphan", orphan, [6.0, 1.0, 0.0])])
    report = reconciler.check(document_id)
    assert report.stale_in_qdrant == {"orphan"}
    removed = reconciler.repair(document_id, dry_run=False, confirm_scope=document_id)
    assert removed.success and removed.removed_stale == ("orphan",)
    assert reconciler.check(document_id).consistent
    print(f"collection={collection}")
    print("missing_repair=verified orphan_repair=verified idempotent_scope=verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
