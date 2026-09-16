from dataclasses import dataclass, field
from typing import Any

from app.rag.models import DocumentChunk


@dataclass
class RetrievalConfig:
    """Controls how retrieval is performed."""

    top_k: int = 5
    similarity_threshold: float | None = None

    def __post_init__(self) -> None:
        if self.top_k < 1:
            raise ValueError("top_k must be >= 1.")

        if self.similarity_threshold is not None:
            if not -1.0 <= self.similarity_threshold <= 1.0:
                raise ValueError(
                    "similarity_threshold must be between -1 and 1."
                )


@dataclass
class RetrievalResult:
    """Final retrieval output for a query."""

    query: str
    chunks: list[DocumentChunk]
    scores: list[float]
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def count(self) -> int:
        return len(self.chunks)