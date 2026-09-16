from dataclasses import dataclass, field
from typing import Any


@dataclass
class ContextItem:
    context_id: str
    chunk_id: str
    content: str
    score: float
    rank: int
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.context_id:
            raise ValueError("context_id cannot be empty.")

        if not self.chunk_id:
            raise ValueError("chunk_id cannot be empty.")

        if not self.content.strip():
            raise ValueError("content cannot be empty.")

        if not isinstance(self.score, (int, float)):
            raise TypeError("score must be numeric.")

        if self.rank < 1:
            raise ValueError("rank must be >= 1.")


@dataclass
class ContextResult:
    items: list[ContextItem]
    text: str
    total_characters: int
    estimated_tokens: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def count(self) -> int:
        return len(self.items)