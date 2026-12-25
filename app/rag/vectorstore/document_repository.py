from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy import delete, select

from app.persistence.database import Database
from app.persistence.models import DocumentChunkRow, DocumentRow
from app.rag.models import Document, DocumentChunk


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class DocumentManifest:
    document_id: str
    filename: str
    content_sha256: str
    chunking_hash: str
    embedding_model: str
    embedding_version: str
    embedding_dimensions: int
    index_status: str
    chunk_count: int


class DocumentRepository:
    """PostgreSQL manifest for documents and chunks, not raw binary storage."""

    def __init__(self, database: Database):
        self.database = database

    def get(self, document_id: str) -> DocumentManifest | None:
        with self.database.session() as session:
            row = session.get(DocumentRow, document_id)
            if row is None:
                return None
            return self._manifest(row)

    def get_chunks(self, document_id: str) -> list[DocumentChunk]:
        with self.database.session() as session:
            row = session.get(DocumentRow, document_id)
            if row is None:
                return []
            return [self._chunk(item) for item in row.chunks]

    def upsert(
        self,
        document: Document,
        chunks: list[DocumentChunk],
        *,
        chunking_hash: str,
        embedding_model: str,
        embedding_version: str,
        embedding_dimensions: int,
        index_status: str = "ready",
    ) -> None:
        content_hash = sha256_text(document.content)
        now = datetime.now(timezone.utc)
        with self.database.session() as session:
            row = session.get(DocumentRow, document.document_id)
            if row is None:
                row = DocumentRow(document_id=document.document_id, created_at=document.created_at)
                session.add(row)
            row.filename = document.filename
            row.content_type = document.content_type
            row.source_path = document.metadata.get("source_path")
            row.content_sha256 = content_hash
            row.chunking_hash = chunking_hash
            row.embedding_model = embedding_model
            row.embedding_version = embedding_version
            row.embedding_dimensions = embedding_dimensions
            row.index_status = index_status
            row.metadata_json = document.metadata
            row.updated_at = now
            session.execute(delete(DocumentChunkRow).where(DocumentChunkRow.document_id == document.document_id))
            session.flush()
            for chunk in chunks:
                session.add(DocumentChunkRow(
                    chunk_id=chunk.chunk_id,
                    document_id=document.document_id,
                    chunk_index=chunk.chunk_index,
                    content=chunk.content,
                    content_sha256=sha256_text(chunk.content),
                    start_char=chunk.start_char,
                    end_char=chunk.end_char,
                    embedding_model=embedding_model,
                    embedding_version=embedding_version,
                    embedding_dimensions=embedding_dimensions,
                    vector_status="ready" if index_status == "ready" else "pending",
                    metadata_json=chunk.metadata,
                ))

    def mark_status(self, document_id: str, status: str) -> None:
        with self.database.session() as session:
            row = session.get(DocumentRow, document_id)
            if row is None:
                raise KeyError(document_id)
            row.index_status = status

    def delete(self, document_id: str) -> None:
        with self.database.session() as session:
            row = session.get(DocumentRow, document_id)
            if row is not None:
                session.delete(row)

    @staticmethod
    def _manifest(row: DocumentRow) -> DocumentManifest:
        return DocumentManifest(row.document_id, row.filename, row.content_sha256, row.chunking_hash, row.embedding_model, row.embedding_version, row.embedding_dimensions, row.index_status, len(row.chunks))

    @staticmethod
    def _chunk(row: DocumentChunkRow) -> DocumentChunk:
        return DocumentChunk(row.chunk_id, row.document_id, row.content, row.chunk_index, row.start_char, row.end_char, row.metadata_json)


def chunking_config_hash(config) -> str:
    payload = {key: value for key, value in vars(config).items() if not key.startswith("_")}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
