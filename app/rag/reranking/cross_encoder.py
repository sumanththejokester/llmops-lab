from __future__ import annotations

from sentence_transformers import CrossEncoder

from app.rag.retrieval.models import RetrievalResult
from app.rag.reranking.base import Reranker
from app.rag.reranking.models import (
    RerankedChunk,
    RerankingConfig,
    RerankingResult,
)


class CrossEncoderReranker(Reranker):
    """Rerank retrieved chunks using a local cross-encoder."""

    def __init__(
        self,
        model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2",
    ) -> None:
        self._model_name = model_name
        self._model = CrossEncoder(
            model_name,
            device="cpu",
        )

    @property
    def model_name(self) -> str:
        return self._model_name

    def rerank(
        self,
        query: str,
        retrieval_result: RetrievalResult,
        config: RerankingConfig | None = None,
    ) -> RerankingResult:
        if not isinstance(query, str):
            raise TypeError("query must be a string.")

        if not query.strip():
            raise ValueError("query cannot be empty.")

        config = config or RerankingConfig()

        if not retrieval_result.chunks:
            return RerankingResult(
                query=query,
                chunks=[],
                metadata={
                    "reranker": self.model_name,
                    "candidate_count": 0,
                },
            )

        pairs = [
            [query, chunk.content]
            for chunk in retrieval_result.chunks
        ]

        scores = self._model.predict(pairs)

        scored_chunks = list(
            zip(
                retrieval_result.chunks,
                scores,
            )
        )

        scored_chunks.sort(
            key=lambda item: float(item[1]),
            reverse=True,
        )

        if config.score_threshold is not None:
            scored_chunks = [
                item
                for item in scored_chunks
                if float(item[1]) >= config.score_threshold
            ]

        scored_chunks = scored_chunks[: config.top_k]

        reranked_chunks = [
            RerankedChunk(
                chunk=chunk,
                score=float(score),
                rank=rank,
            )
            for rank, (chunk, score) in enumerate(
                scored_chunks,
                start=1,
            )
        ]

        return RerankingResult(
            query=query,
            chunks=reranked_chunks,
            metadata={
                "reranker": self.model_name,
                "candidate_count": len(
                    retrieval_result.chunks
                ),
                "returned_count": len(
                    reranked_chunks
                ),
                "top_k": config.top_k,
                "score_threshold": config.score_threshold,
            },
        )