from __future__ import annotations

from app.rag.retrieval.base import RetrievalEngine
from app.rag.retrieval.models import RetrievalConfig, RetrievalResult


class HybridRetrievalEngine(RetrievalEngine):
    """Combine dense and BM25 retrieval using Reciprocal Rank Fusion."""

    def __init__(
        self,
        dense_engine: RetrievalEngine,
        bm25_engine: RetrievalEngine,
        rrf_k: int = 60,
    ) -> None:
        if rrf_k <= 0:
            raise ValueError("rrf_k must be > 0.")

        self._dense_engine = dense_engine
        self._bm25_engine = bm25_engine
        self._rrf_k = rrf_k

    def set_chunks(self, chunks: list) -> None:
        """Update the chunks used by the BM25 component."""

        if not chunks:
            raise ValueError("chunks cannot be empty.")

        if not hasattr(self._bm25_engine, "set_chunks"):
            raise TypeError(
                "bm25_engine must support set_chunks()."
            )

        self._bm25_engine.set_chunks(chunks)
         
    def retrieve(
        self,
        query: str,
        config: RetrievalConfig | None = None,
    ) -> RetrievalResult:
        if not isinstance(query, str):
            raise TypeError("query must be a string.")

        if not query.strip():
            raise ValueError("query cannot be empty.")

        config = config or RetrievalConfig()

        dense_result = self._dense_engine.retrieve(
            query,
            config,
        )

        bm25_result = self._bm25_engine.retrieve(
            query,
            config,
        )

        fused_scores: dict[str, float] = {}
        chunks: dict[str, object] = {}

        for rank, chunk in enumerate(
            dense_result.chunks,
            start=1,
        ):
            fused_scores[chunk.chunk_id] = (
                fused_scores.get(chunk.chunk_id, 0.0)
                + 1.0 / (self._rrf_k + rank)
            )
            chunks[chunk.chunk_id] = chunk

        for rank, chunk in enumerate(
            bm25_result.chunks,
            start=1,
        ):
            fused_scores[chunk.chunk_id] = (
                fused_scores.get(chunk.chunk_id, 0.0)
                + 1.0 / (self._rrf_k + rank)
            )
            chunks[chunk.chunk_id] = chunk

        ranked_ids = sorted(
            fused_scores,
            key=fused_scores.get,
            reverse=True,
        )

        ranked_ids = ranked_ids[: config.top_k]

        retrieved_chunks = [
            chunks[chunk_id]
            for chunk_id in ranked_ids
        ]

        scores = [
            fused_scores[chunk_id]
            for chunk_id in ranked_ids
        ]

        return RetrievalResult(
            query=query,
            chunks=retrieved_chunks,
            scores=scores,
            metadata={
                "retrieval_strategy": "hybrid_rrf",
                "dense_strategy": "dense",
                "keyword_strategy": "bm25",
                "rrf_k": self._rrf_k,
                "top_k": config.top_k,
                "dense_count": dense_result.count,
                "bm25_count": bm25_result.count,
            },
        )