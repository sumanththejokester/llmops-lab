from abc import ABC, abstractmethod

from app.rag.retrieval.models import RetrievalResult
from app.rag.reranking.models import RerankingConfig, RerankingResult


class Reranker(ABC):
    """Interface for reranking retrieved document chunks."""

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Return the reranker model name."""
        raise NotImplementedError

    @abstractmethod
    def rerank(
        self,
        query: str,
        retrieval_result: RetrievalResult,
        config: RerankingConfig | None = None,
    ) -> RerankingResult:
        """Rerank retrieved chunks for a query."""
        raise NotImplementedError