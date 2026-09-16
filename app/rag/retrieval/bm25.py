from __future__ import annotations

import math
import re
from collections import Counter

from app.rag.models import DocumentChunk
from app.rag.retrieval.base import RetrievalEngine
from app.rag.retrieval.models import RetrievalConfig, RetrievalResult


class BM25RetrievalEngine(RetrievalEngine):
    """Keyword-based retrieval using the BM25 scoring algorithm."""

    def __init__(self, chunks: list[DocumentChunk]) -> None:
        if not chunks:
            raise ValueError("chunks cannot be empty.")

        self._chunks = list(chunks)
        self._tokenized_chunks = [
            self._tokenize(chunk.content)
            for chunk in self._chunks
        ]

        self._document_frequency: Counter[str] = Counter()

        for tokens in self._tokenized_chunks:
            for token in set(tokens):
                self._document_frequency[token] += 1

        self._document_count = len(self._chunks)

        self._average_document_length = (
            sum(len(tokens) for tokens in self._tokenized_chunks)
            / self._document_count
        )

    def set_chunks(self, chunks: list[DocumentChunk]) -> None:
        """Replace the chunks indexed by this BM25 engine."""

        if not chunks:
            raise ValueError("chunks cannot be empty.")

        self._chunks = list(chunks)

        self._tokenized_chunks = [
            self._tokenize(chunk.content)
            for chunk in self._chunks
        ]

        self._document_frequency = Counter()

        for tokens in self._tokenized_chunks:
            for token in set(tokens):
                self._document_frequency[token] += 1

        self._document_count = len(self._chunks)

        self._average_document_length = (
            sum(len(tokens) for tokens in self._tokenized_chunks)
            / self._document_count
        )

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

        query_tokens = self._tokenize(query)

        scored_chunks: list[tuple[DocumentChunk, float]] = []

        for chunk, tokens in zip(
            self._chunks,
            self._tokenized_chunks,
        ):
            score = self._bm25_score(query_tokens, tokens)

            scored_chunks.append((chunk, score))

        scored_chunks.sort(
            key=lambda item: item[1],
            reverse=True,
        )

        top_results = scored_chunks[: config.top_k]

        if config.similarity_threshold is not None:
            top_results = [
                item
                for item in top_results
                if item[1] >= config.similarity_threshold
            ]

        chunks = [item[0] for item in top_results]
        scores = [item[1] for item in top_results]

        return RetrievalResult(
            query=query,
            chunks=chunks,
            scores=scores,
            metadata={
                "retrieval_strategy": "bm25",
                "top_k": config.top_k,
                "similarity_threshold": config.similarity_threshold,
                "candidate_count": len(scored_chunks),
            },
        )

    def _bm25_score(
        self,
        query_tokens: list[str],
        document_tokens: list[str],
        k1: float = 1.5,
        b: float = 0.75,
    ) -> float:
        document_length = len(document_tokens)

        if document_length == 0:
            return 0.0

        term_frequency = Counter(document_tokens)

        score = 0.0

        for term in query_tokens:
            frequency = term_frequency.get(term, 0)

            if frequency == 0:
                continue

            document_frequency = self._document_frequency.get(
                term,
                0,
            )

            idf = math.log(
                1
                + (
                    self._document_count - document_frequency + 0.5
                )
                / (
                    document_frequency + 0.5
                )
            )

            numerator = frequency * (k1 + 1)

            denominator = frequency + k1 * (
                1
                - b
                + b
                * (
                    document_length
                    / self._average_document_length
                )
            )

            score += idf * (numerator / denominator)

        return score

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        return re.findall(
            r"\b\w+\b",
            text.lower(),
        )