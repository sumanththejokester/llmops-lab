from __future__ import annotations

from app.rag.models import Document
from app.rag.vectorstore.models import VectorRecord
from app.rag.vectorstore.document_repository import DocumentRepository, chunking_config_hash
from app.rag.vectorstore.indexer import VectorIndexer


class PersistentDocumentIndexer:
    """Idempotent chunk/embedding/index workflow coordinated by PostgreSQL metadata."""

    def __init__(self, chunker, config, embedding_provider, vector_store, repository: DocumentRepository, cache=None):
        self.chunker = chunker
        self.config = config
        self.embedding_provider = embedding_provider
        self.vector_store = vector_store
        self.repository = repository
        self.cache = cache

    def index(self, document: Document) -> dict[str, object]:
        if not isinstance(document, Document):
            raise TypeError("document must be a Document")
        chunks = self.chunker.chunk(document, self.config).chunks
        signature = chunking_config_hash(self.config)
        existing = self.repository.get(document.document_id)
        embedding_version = getattr(self.embedding_provider, "version", "v1")
        compatible = existing and existing.content_sha256 == self._content_hash(document.content) and existing.embedding_model == self.embedding_provider.model_name and existing.embedding_version == embedding_version and existing.embedding_dimensions == self.embedding_provider.dimensions
        if compatible and existing.chunking_hash == signature and existing.chunk_count == len(chunks) and self.vector_store.count_for_document(document.document_id) == len(chunks):
            return {"indexed": 0, "reused": len(chunks), "idempotent": True}
        if self.cache is not None:
            self.cache.invalidate(f"retrieval:{document.document_id}:")
        old_chunks = {chunk.chunk_id: chunk for chunk in self.repository.get_chunks(document.document_id)} if compatible else {}
        reusable_embeddings = {
            chunk.chunk_id: self.vector_store.get_embedding(chunk.chunk_id)
            for chunk in chunks
            if old_chunks.get(chunk.chunk_id) is not None and old_chunks[chunk.chunk_id].content == chunk.content and self.vector_store.contains(chunk.chunk_id)
        }
        # Mark metadata non-queryable before touching the derived index.  A
        # failed replacement therefore cannot advertise a ready generation.
        self.repository.upsert(document, chunks, chunking_hash=signature,
                               embedding_model=self.embedding_provider.model_name,
                               embedding_version=embedding_version,
                               embedding_dimensions=self.embedding_provider.dimensions,
                               index_status="indexing")
        self.vector_store.delete_document(document.document_id)
        reused_records = []
        missing_chunks = []
        for chunk in chunks:
            old = old_chunks.get(chunk.chunk_id)
            embedding = reusable_embeddings.get(chunk.chunk_id) if old and old.content == chunk.content else None
            if embedding is not None:
                reused_records.append(VectorRecord(chunk.chunk_id, chunk, embedding, {**chunk.metadata, "embedding_model": self.embedding_provider.model_name, "embedding_version": embedding_version}))
            else:
                missing_chunks.append(chunk)
        if reused_records:
            self.vector_store.add(reused_records)
        if missing_chunks:
            VectorIndexer(self.embedding_provider, self.vector_store).index_chunks(missing_chunks)
        self.repository.mark_status(document.document_id, "ready")
        return {"indexed": len(missing_chunks), "reused": len(reused_records), "idempotent": False}

    def delete(self, document_id: str) -> None:
        self.vector_store.delete_document(document_id)
        self.repository.delete(document_id)
        if self.cache is not None:
            self.cache.invalidate(f"retrieval:{document_id}:")

    @staticmethod
    def _content_hash(content: str) -> str:
        from app.rag.vectorstore.document_repository import sha256_text
        return sha256_text(content)
