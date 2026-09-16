from dataclasses import dataclass, field
from typing import Any

from app.rag.models import DocumentChunk


@dataclass
class RerankingConfig:
    top_k: int = 3
    score_threshold: float | None = None

    def __post_init__(self) -> None:
        if self.top_k < 1:
            raise ValueError("top_k must be >= 1.")

        if self.score_threshold is not None:
            if not isinstance(self.score_threshold, (int, float)):
                raise TypeError("score_threshold must be numeric.")

    @property
    def threshold_enabled(self) -> bool:
        return self.score_threshold is not None


@dataclass
class RerankedChunk:
    chunk: DocumentChunk
    score: float
    rank: int
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.score, (int, float)):
            raise TypeError("score must be numeric.")

        if self.rank < 1:
            raise ValueError("rank must be >= 1.")


@dataclass
class RerankingResult:
    query: str
    chunks: list[RerankedChunk]
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def count(self) -> int:
        return len(self.chunks)