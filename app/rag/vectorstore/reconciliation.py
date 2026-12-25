from __future__ import annotations

from dataclasses import dataclass

from app.rag.vectorstore.document_repository import DocumentRepository


@dataclass(frozen=True)
class ReconciliationReport:
    document_id: str
    postgres_chunk_ids: set[str]
    qdrant_chunk_ids: set[str]
    missing_in_qdrant: set[str]
    stale_in_qdrant: set[str]
    consistent: bool


class VectorReconciler:
    """Read-only consistency check; repair remains an explicit indexing action."""

    def __init__(self, repository: DocumentRepository, vector_store):
        self.repository = repository
        self.vector_store = vector_store

    def check(self, document_id: str) -> ReconciliationReport:
        postgres_ids = {chunk.chunk_id for chunk in self.repository.get_chunks(document_id)}
        qdrant_ids = self.vector_store.list_record_ids(document_id)
        missing = postgres_ids - qdrant_ids
        stale = qdrant_ids - postgres_ids
        return ReconciliationReport(document_id, postgres_ids, qdrant_ids, missing, stale, not missing and not stale)
