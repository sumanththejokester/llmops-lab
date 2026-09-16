from dataclasses import dataclass, field
from typing import Any


@dataclass
class Citation:
    citation_id: str
    chunk_id: str
    rank: int
    score: float
    source: str | None = None
    page: int | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.citation_id:
            raise ValueError("citation_id cannot be empty.")

        if not self.chunk_id:
            raise ValueError("chunk_id cannot be empty.")

        if self.rank < 1:
            raise ValueError("rank must be >= 1.")

        if not isinstance(self.score, (int, float)):
            raise TypeError("score must be numeric.")


@dataclass
class CitationResult:
    citations: list[Citation]
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def count(self) -> int:
        return len(self.citations)