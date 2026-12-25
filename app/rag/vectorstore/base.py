from abc import ABC, abstractmethod

from app.rag.vectorstore.models import (
    VectorRecord,
    VectorSearchResult,
)


class VectorStore(ABC):
    """
    Abstract interface for storing and searching vector records.
    """

    @abstractmethod
    def add(self, records: list[VectorRecord]) -> None:
        """Add vector records to the store."""
        raise NotImplementedError

    @abstractmethod
    def search(
        self,
        query_embedding: list[float],
        top_k: int = 5,
    ) -> list[VectorSearchResult]:
        """Return the most similar records."""
        raise NotImplementedError

    @abstractmethod
    def delete(self, record_ids: list[str]) -> None:
        """Delete records by ID."""
        raise NotImplementedError

    @abstractmethod
    def count(self) -> int:
        """Return the number of stored records."""
        raise NotImplementedError

    @abstractmethod
    def clear(self) -> None:
        """Remove all records."""
        raise NotImplementedError

    def set_scope(self, document_id: str | None) -> None:
        """Limit subsequent searches to one document when supported."""

    def contains(self, record_id: str) -> bool:
        return False

    def get_embedding(self, record_id: str) -> list[float] | None:
        return None

    def list_record_ids(self, document_id: str) -> set[str]:
        return set()

    def delete_document(self, document_id: str) -> None:
        raise NotImplementedError

    def count_for_document(self, document_id: str) -> int:
        self.set_scope(document_id)
        return self.count()
