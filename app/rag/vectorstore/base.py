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