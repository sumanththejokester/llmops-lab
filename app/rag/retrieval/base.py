from abc import ABC, abstractmethod

from app.rag.retrieval.models import RetrievalConfig, RetrievalResult


class RetrievalEngine(ABC):
    """Abstract interface for document retrieval."""

    @abstractmethod
    def retrieve(
        self,
        query: str,
        config: RetrievalConfig | None = None,
    ) -> RetrievalResult:
        """Retrieve relevant document chunks for a query."""
        raise NotImplementedError