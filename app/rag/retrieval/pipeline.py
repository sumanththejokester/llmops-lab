from __future__ import annotations

from app.rag.retrieval.base import RetrievalEngine
from app.rag.retrieval.models import RetrievalConfig
from app.rag.reranking.base import Reranker
from app.rag.reranking.models import RerankingConfig, RerankingResult


class RetrievalRerankingPipeline:
    """Run retrieval followed by reranking."""

    def __init__(
        self,
        retrieval_engine: RetrievalEngine,
        reranker: Reranker,
    ) -> None:
        self._retrieval_engine = retrieval_engine
        self._reranker = reranker
        
    def set_chunks(self, chunks: list) -> None:
        """Update document chunks used by the underlying retrieval engine."""

        if not chunks:
            raise ValueError("chunks cannot be empty.")

        if not hasattr(self._retrieval_engine, "set_chunks"):
            raise TypeError(
                "retrieval_engine must support set_chunks()."
            )

        self._retrieval_engine.set_chunks(chunks)

    def run(
        self,
        query: str,
        retrieval_config: RetrievalConfig | None = None,
        reranking_config: RerankingConfig | None = None,
    ) -> RerankingResult:
        retrieval_result = self._retrieval_engine.retrieve(
            query,
            retrieval_config,
        )

        return self._reranker.rerank(
            query,
            retrieval_result,
            reranking_config,
        )