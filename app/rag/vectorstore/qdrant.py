from __future__ import annotations

from uuid import NAMESPACE_URL, uuid5

from qdrant_client import QdrantClient, models

from app.rag.models import DocumentChunk
from app.rag.vectorstore.base import VectorStore
from app.rag.vectorstore.models import VectorRecord, VectorSearchResult


class QdrantVectorStore(VectorStore):
    """Qdrant-backed vector store with payload-level document isolation."""

    def __init__(
        self,
        url: str = "http://127.0.0.1:6333",
        collection_name: str = "llmops_chunks",
        dimensions: int | None = None,
        timeout: int = 5,
        hnsw_m: int = 16,
        hnsw_ef_construct: int = 100,
        client: QdrantClient | None = None,
        tenant_id: str | None = None,
    ) -> None:
        self.collection_name = collection_name
        self._dimensions = dimensions
        self._hnsw_m = hnsw_m
        self._hnsw_ef_construct = hnsw_ef_construct
        self.client = client or QdrantClient(url=url, timeout=timeout)
        self._scope_document_id: str | None = None
        self._tenant_id = tenant_id
        if dimensions is not None:
            self._ensure_collection(dimensions)

    @staticmethod
    def point_id(record_id: str) -> str:
        return str(uuid5(NAMESPACE_URL, f"llmops:{record_id}"))

    def _ensure_collection(self, dimensions: int) -> None:
        self._dimensions = dimensions
        if not self.client.collection_exists(self.collection_name):
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(
                    size=dimensions,
                    distance=models.Distance.COSINE,
                ),
                hnsw_config=models.HnswConfigDiff(
                    m=self._hnsw_m,
                    ef_construct=self._hnsw_ef_construct,
                ),
                on_disk_payload=True,
            )
        else:
            info = self.client.get_collection(self.collection_name)
            configured = info.config.params.vectors
            if isinstance(configured, dict):
                configured = next(iter(configured.values()))
            if configured.size != dimensions:
                raise ValueError("Qdrant collection dimensions do not match embedding dimensions.")

    def set_scope(self, document_id: str | None) -> None:
        self._scope_document_id = document_id

    def set_tenant(self, tenant_id: str | None) -> None:
        """Set the trusted tenant scope used for every read and write."""
        self._tenant_id = tenant_id

    def _filter(self, document_id: str | None = None):
        document_id = document_id or self._scope_document_id
        must = []
        if self._tenant_id:
            must.append(models.FieldCondition(key="tenant_id", match=models.MatchValue(value=self._tenant_id)))
        if document_id:
            must.append(models.FieldCondition(key="document_id", match=models.MatchValue(value=document_id)))
        if not must:
            return None
        return models.Filter(must=must)

    def add(self, records: list[VectorRecord]) -> None:
        if not records:
            raise ValueError("records cannot be empty.")
        dimensions = len(records[0].embedding)
        self._ensure_collection(dimensions)
        if any(len(record.embedding) != dimensions for record in records):
            raise ValueError("all embeddings must have the same dimensions.")
        points = []
        for record in records:
            record_tenant = (record.metadata or {}).get("tenant_id")
            if self._tenant_id is not None and record_tenant != self._tenant_id:
                raise PermissionError("Vector record tenant does not match the trusted scope.")
            points.append(models.PointStruct(
                id=self.point_id(record.record_id),
                vector=record.embedding,
                payload={
                    "record_id": record.record_id,
                    "document_id": record.chunk.document_id,
                    "chunk_id": record.chunk.chunk_id,
                    "content": record.chunk.content,
                    "chunk_index": record.chunk.chunk_index,
                    "start_char": record.chunk.start_char,
                    "end_char": record.chunk.end_char,
                    "chunk_metadata": record.chunk.metadata,
                    "metadata": record.metadata,
                    "tenant_id": record_tenant,
                },
            ))
        self.client.upsert(self.collection_name, points=points, wait=True)

    def search(self, query_embedding: list[float], top_k: int = 5, *, exact: bool = False) -> list[VectorSearchResult]:
        if not query_embedding:
            raise ValueError("query_embedding cannot be empty.")
        if top_k < 1:
            raise ValueError("top_k must be >= 1.")
        response = self.client.query_points(
            collection_name=self.collection_name,
            query=query_embedding,
            query_filter=self._filter(),
            limit=top_k,
            with_payload=True,
            with_vectors=True,
            search_params=models.SearchParams(exact=exact),
        )
        results = []
        for rank, point in enumerate(response.points, start=1):
            payload = point.payload or {}
            chunk = DocumentChunk(
                chunk_id=payload["chunk_id"],
                document_id=payload["document_id"],
                content=payload["content"],
                chunk_index=payload["chunk_index"],
                start_char=payload.get("start_char"),
                end_char=payload.get("end_char"),
                metadata=payload.get("chunk_metadata", {}),
            )
            results.append(VectorSearchResult(
                record=VectorRecord(payload.get("record_id", chunk.chunk_id), chunk, list(point.vector or query_embedding), payload.get("metadata", {})),
                score=float(point.score),
                rank=rank,
            ))
        return results

    def compare_exact_and_hnsw(self, query_embedding: list[float], top_k: int = 5) -> dict[str, object]:
        """Return an evidence record for ANN versus exact retrieval on the same collection."""
        hnsw = self.search(query_embedding, top_k, exact=False)
        exact = self.search(query_embedding, top_k, exact=True)
        hnsw_ids = [item.record.record_id for item in hnsw]
        exact_ids = [item.record.record_id for item in exact]
        overlap = len(set(hnsw_ids) & set(exact_ids))
        return {
            "hnsw_ids": hnsw_ids,
            "exact_ids": exact_ids,
            "overlap": overlap,
            "recall_at_k": overlap / max(1, len(exact_ids)),
            "top_k": top_k,
        }

    def contains(self, record_id: str) -> bool:
        return bool(self.client.retrieve(self.collection_name, [self.point_id(record_id)], with_payload=False))

    def get_embedding(self, record_id: str) -> list[float] | None:
        points = self.client.retrieve(self.collection_name, [self.point_id(record_id)], with_payload=False, with_vectors=True)
        return list(points[0].vector) if points and points[0].vector else None

    def list_record_ids(self, document_id: str) -> set[str]:
        records, _ = self.client.scroll(self.collection_name, scroll_filter=self._filter(document_id), with_payload=["record_id"], with_vectors=False, limit=10000)
        return {item.payload["record_id"] for item in records if item.payload and item.payload.get("record_id")}

    def delete(self, record_ids: list[str]) -> None:
        if not record_ids:
            raise ValueError("record_ids cannot be empty.")
        self.client.delete(self.collection_name, points_selector=models.PointIdsList(points=[self.point_id(item) for item in record_ids]), wait=True)

    def delete_document(self, document_id: str) -> None:
        self.client.delete(self.collection_name, points_selector=models.FilterSelector(filter=self._filter(document_id)), wait=True)

    def count(self, document_id: str | None = None) -> int:
        result = self.client.count(self.collection_name, count_filter=self._filter(document_id), exact=True)
        return int(result.count)

    def clear(self) -> None:
        if self._scope_document_id:
            self.delete_document(self._scope_document_id)
        elif self.client.collection_exists(self.collection_name):
            self.client.delete_collection(self.collection_name)
            if self._dimensions:
                self._ensure_collection(self._dimensions)
