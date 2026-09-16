from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RetrievalMetricResult:
    recall_at_k: float
    precision_at_k: float
    reciprocal_rank: float
    k: int


class RetrievalMetrics:
    """Calculate retrieval quality metrics for one evaluation case."""

    @staticmethod
    def recall_at_k(
        retrieved_chunks: list[str],
        relevant_chunks: list[str],
        k: int,
    ) -> float:
        if k <= 0:
            raise ValueError("k must be greater than zero.")

        if not relevant_chunks:
            return 0.0

        retrieved = set(retrieved_chunks[:k])
        relevant = set(relevant_chunks)

        return len(retrieved & relevant) / len(relevant)

    @staticmethod
    def precision_at_k(
        retrieved_chunks: list[str],
        relevant_chunks: list[str],
        k: int,
    ) -> float:
        if k <= 0:
            raise ValueError("k must be greater than zero.")

        retrieved = retrieved_chunks[:k]

        if not retrieved:
            return 0.0

        relevant = set(relevant_chunks)

        return sum(
            chunk_id in relevant
            for chunk_id in retrieved
        ) / len(retrieved)

    @staticmethod
    def reciprocal_rank(
        retrieved_chunks: list[str],
        relevant_chunks: list[str],
    ) -> float:
        if not relevant_chunks:
            return 0.0

        relevant = set(relevant_chunks)

        for rank, chunk_id in enumerate(
            retrieved_chunks,
            start=1,
        ):
            if chunk_id in relevant:
                return 1.0 / rank

        return 0.0

    @classmethod
    def calculate(
        cls,
        retrieved_chunks: list[str],
        relevant_chunks: list[str],
        k: int = 5,
    ) -> RetrievalMetricResult:
        return RetrievalMetricResult(
            recall_at_k=cls.recall_at_k(
                retrieved_chunks,
                relevant_chunks,
                k,
            ),
            precision_at_k=cls.precision_at_k(
                retrieved_chunks,
                relevant_chunks,
                k,
            ),
            reciprocal_rank=cls.reciprocal_rank(
                retrieved_chunks,
                relevant_chunks,
            ),
            k=k,
        )