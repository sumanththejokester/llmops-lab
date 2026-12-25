from __future__ import annotations

import math

from app.rag.vectorstore.base import VectorStore
from app.rag.vectorstore.models import (
    VectorRecord,
    VectorSearchResult,
)


class InMemoryVectorStore(VectorStore):
    """
    Simple local vector store using Python memory.

    Useful for development and testing before introducing
    persistent vector database storage.
    """

    def __init__(self) -> None:
        self._records: dict[str, VectorRecord] = {}
        self._scope_document_id: str | None = None

    def set_scope(self, document_id: str | None) -> None:
        self._scope_document_id = document_id

    def add(self, records: list[VectorRecord]) -> None:
        if not records:
            raise ValueError("records cannot be empty.")

        for record in records:
            self._records[record.record_id] = record

    def search(
        self,
        query_embedding: list[float],
        top_k: int = 5,
    ) -> list[VectorSearchResult]:
        if not query_embedding:
            raise ValueError("query_embedding cannot be empty.")

        if not all(
            isinstance(value, (int, float))
            for value in query_embedding
        ):
            raise TypeError(
                "query_embedding must contain only numeric values."
            )

        if top_k < 1:
            raise ValueError("top_k must be >= 1.")

        scored_records: list[tuple[VectorRecord, float]] = []

        for record in self._records.values():
            if self._scope_document_id and record.chunk.document_id != self._scope_document_id:
                continue
            if len(record.embedding) != len(query_embedding):
                raise ValueError(
                    "query embedding dimensions do not match "
                    "stored embedding dimensions."
                )

            score = self._cosine_similarity(
                query_embedding,
                record.embedding,
            )

            scored_records.append((record, score))

        scored_records.sort(
            key=lambda item: item[1],
            reverse=True,
        )

        results = []

        for rank, (record, score) in enumerate(
            scored_records[:top_k],
            start=1,
        ):
            results.append(
                VectorSearchResult(
                    record=record,
                    score=score,
                    rank=rank,
                )
            )

        return results

    def delete(self, record_ids: list[str]) -> None:
        if not record_ids:
            raise ValueError("record_ids cannot be empty.")

        for record_id in record_ids:
            self._records.pop(record_id, None)

    def count(self) -> int:
        if self._scope_document_id:
            return sum(record.chunk.document_id == self._scope_document_id for record in self._records.values())
        return len(self._records)

    def contains(self, record_id: str) -> bool:
        return record_id in self._records

    def get_embedding(self, record_id: str) -> list[float] | None:
        record = self._records.get(record_id)
        return list(record.embedding) if record else None

    def list_record_ids(self, document_id: str) -> set[str]:
        return {record_id for record_id, record in self._records.items() if record.chunk.document_id == document_id}

    def delete_document(self, document_id: str) -> None:
        self.delete([record_id for record_id, record in self._records.items() if record.chunk.document_id == document_id]) if any(record.chunk.document_id == document_id for record in self._records.values()) else None

    def clear(self) -> None:
        self._records.clear()

    @staticmethod
    def _cosine_similarity(
        vector_a: list[float],
        vector_b: list[float],
    ) -> float:
        dot_product = sum(
            a * b
            for a, b in zip(vector_a, vector_b)
        )

        magnitude_a = math.sqrt(
            sum(value * value for value in vector_a)
        )

        magnitude_b = math.sqrt(
            sum(value * value for value in vector_b)
        )

        if magnitude_a == 0 or magnitude_b == 0:
            return 0.0

        return dot_product / (magnitude_a * magnitude_b)
