from __future__ import annotations

from uuid import uuid4

from app.rag.context.models import ContextItem, ContextResult
from app.rag.reranking.models import RerankingResult
from app.rag.context.tokens import ApproximateTokenEstimator


class ContextBuilder:
    def build(self, reranking_result: RerankingResult) -> ContextResult:
        raise NotImplementedError


class DefaultContextBuilder(ContextBuilder):
    def __init__(
        self,
        max_characters: int = 6000,
        max_tokens: int | None = 1500,
        separator: str = "\n\n---\n\n",
        token_estimator: ApproximateTokenEstimator | None = None,
    ) -> None:
        if max_characters <= 0:
            raise ValueError("max_characters must be > 0.")

        if max_tokens is not None and max_tokens <= 0:
            raise ValueError("max_tokens must be > 0.")

        if not separator:
            raise ValueError("separator cannot be empty.")

        self._max_characters = max_characters
        self._max_tokens = max_tokens
        self._separator = separator
        self._token_estimator = token_estimator or ApproximateTokenEstimator()

    def build(self, reranking_result: RerankingResult) -> ContextResult:
        if not isinstance(reranking_result, RerankingResult):
            raise TypeError("reranking_result must be a RerankingResult.")

        items: list[ContextItem] = []
        context_parts: list[str] = []
        total_characters = 0
        estimated_tokens = 0

        for reranked_chunk in reranking_result.chunks:
            content = reranked_chunk.chunk.content.strip()
            separator = self._separator if context_parts else ""

            projected_text = separator + content

            projected_characters = (
                total_characters + len(projected_text)
            )

            projected_tokens = estimated_tokens + self._token_estimator.estimate(
                projected_text
            )

            if projected_characters > self._max_characters:
                break

            if (
                self._max_tokens is not None
                and projected_tokens > self._max_tokens
            ):
                break

            item = ContextItem(
                context_id=str(uuid4()),
                chunk_id=reranked_chunk.chunk.chunk_id,
                content=content,
                score=reranked_chunk.score,
                rank=reranked_chunk.rank,
                metadata={
                    **reranked_chunk.chunk.metadata,
                    **reranked_chunk.metadata,
                },
            )

            items.append(item)
            context_parts.append(content)

            total_characters = projected_characters
            estimated_tokens = projected_tokens

        text = self._separator.join(context_parts)

        return ContextResult(
            items=items,
            text=text,
            total_characters=total_characters,
            estimated_tokens=estimated_tokens,
            metadata={
                "builder": "default",
                "max_characters": self._max_characters,
                "max_tokens": self._max_tokens,
                "separator": self._separator,
                "candidate_count": reranking_result.count,
                "included_count": len(items),
                "estimated_tokens": estimated_tokens,
            },
        )