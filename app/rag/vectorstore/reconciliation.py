from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from app.rag.vectorstore.document_repository import DocumentRepository
from app.rag.vectorstore.models import VectorRecord


@dataclass(frozen=True)
class ReconciliationReport:
    document_id: str
    postgres_chunk_ids: set[str]
    qdrant_chunk_ids: set[str]
    missing_in_qdrant: set[str]
    stale_in_qdrant: set[str]
    consistent: bool

    def to_dict(self) -> dict[str, Any]:
        return {"document_id": self.document_id, "postgres_chunk_ids": sorted(self.postgres_chunk_ids),
                "qdrant_chunk_ids": sorted(self.qdrant_chunk_ids), "missing_in_qdrant": sorted(self.missing_in_qdrant),
                "stale_in_qdrant": sorted(self.stale_in_qdrant), "consistent": self.consistent}


@dataclass(frozen=True)
class RepairResult:
    document_id: str
    dry_run: bool
    repaired_missing: tuple[str, ...]
    removed_stale: tuple[str, ...]
    skipped: tuple[str, ...]
    failed: tuple[dict[str, str], ...]
    completed_at: datetime

    @property
    def success(self) -> bool:
        return not self.failed


class VectorReconciler:
    """Scoped consistency check with explicit, bounded repair."""

    def __init__(self, repository: DocumentRepository, vector_store):
        self.repository = repository
        self.vector_store = vector_store

    def check(self, document_id: str) -> ReconciliationReport:
        postgres_ids = {chunk.chunk_id for chunk in self.repository.get_chunks(document_id)}
        qdrant_ids = self.vector_store.list_record_ids(document_id)
        missing = postgres_ids - qdrant_ids
        stale = qdrant_ids - postgres_ids
        return ReconciliationReport(document_id, postgres_ids, qdrant_ids, missing, stale, not missing and not stale)

    def repair(self, document_id: str, *, embedding_provider=None, cache=None,
               dry_run: bool = True, confirm_scope: str | None = None,
               max_items: int = 100) -> RepairResult:
        """Repair one document only; no collection-wide or unknown-vector deletion.

        `confirm_scope` must equal the document ID for a mutating call.  A
        missing vector requires an embedding provider.  Existing vectors are
        never overwritten by this operation.
        """
        if not document_id or max_items < 1:
            raise ValueError("document_id and positive max_items are required")
        report = self.check(document_id)
        requested = len(report.missing_in_qdrant) + len(report.stale_in_qdrant)
        if requested > max_items:
            raise ValueError("reconciliation repair exceeds max_items")
        if dry_run:
            return RepairResult(document_id, True, tuple(sorted(report.missing_in_qdrant)),
                                tuple(sorted(report.stale_in_qdrant)), (), (), datetime.now(timezone.utc))
        if confirm_scope != document_id:
            raise PermissionError("repair requires explicit document scope confirmation")
        if report.missing_in_qdrant and embedding_provider is None:
            raise ValueError("embedding_provider is required to repair missing vectors")
        repaired: list[str] = []
        removed: list[str] = []
        skipped: list[str] = []
        failed: list[dict[str, str]] = []
        chunks = {chunk.chunk_id: chunk for chunk in self.repository.get_chunks(document_id)}
        for chunk_id in sorted(report.missing_in_qdrant):
            chunk = chunks.get(chunk_id)
            if chunk is None:
                failed.append({"chunk_id": chunk_id, "error": "authoritative chunk disappeared"})
                continue
            try:
                embedding = embedding_provider.embed(chunk.content)
                self.vector_store.add([VectorRecord(chunk.chunk_id, chunk, embedding, {**chunk.metadata, "repaired_at": datetime.now(timezone.utc).isoformat()})])
                repaired.append(chunk_id)
            except Exception as exc:
                failed.append({"chunk_id": chunk_id, "error": f"{type(exc).__name__}: repair failed"})
        if report.stale_in_qdrant:
            try:
                self.vector_store.delete(sorted(report.stale_in_qdrant))
                removed.extend(sorted(report.stale_in_qdrant))
            except Exception as exc:
                failed.append({"document_id": document_id, "error": f"{type(exc).__name__}: stale deletion failed"})
        if (repaired or removed) and cache is not None:
            cache.invalidate(f"retrieval:{document_id}:")
        return RepairResult(document_id, False, tuple(repaired), tuple(removed), tuple(skipped), tuple(failed), datetime.now(timezone.utc))
