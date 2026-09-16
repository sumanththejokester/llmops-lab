from dataclasses import dataclass, field
from typing import Any

from app.rag.models import DocumentChunk


@dataclass
class VectorRecord:
    """
    A chunk together with its embedding as stored in a vector store.
    """

    record_id: str
    chunk: DocumentChunk
    embedding: list[float]
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.record_id:
            raise ValueError("record_id cannot be empty.")

        if not isinstance(self.embedding, list):
            raise TypeError("embedding must be a list.")

        if not self.embedding:
            raise ValueError("embedding cannot be empty.")

        if not all(
            isinstance(value, (int, float))
            for value in self.embedding
        ):
            raise TypeError(
                "embedding must contain only numeric values."
            )


@dataclass
class VectorSearchResult:
    """
    One result returned by a vector similarity search.
    """

    record: VectorRecord
    score: float
    rank: int

    def __post_init__(self) -> None:
        if not isinstance(self.score, (int, float)):
            raise TypeError("score must be numeric.")

        if self.rank < 1:
            raise ValueError("rank must be >= 1.")