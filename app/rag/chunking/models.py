from dataclasses import dataclass, field
from typing import Any


@dataclass
class ChunkingConfig:
    """Configuration shared by chunking strategies."""

    strategy: str = "recursive"
    chunk_size: int = 500
    chunk_overlap: int = 50
    similarity_threshold: float = 0.75
    min_chunk_size: int = 100

    def __post_init__(self) -> None:
        valid_strategies = {
            "fixed",
            "recursive",
            "semantic",
        }

        if self.strategy not in valid_strategies:
            raise ValueError(
                f"Unsupported chunking strategy: {self.strategy}"
            )

        if self.chunk_size <= 0:
            raise ValueError(
                "chunk_size must be > 0."
            )

        if self.chunk_overlap < 0:
            raise ValueError(
                "chunk_overlap must be >= 0."
            )

        if self.chunk_overlap >= self.chunk_size:
            raise ValueError(
                "chunk_overlap must be smaller than chunk_size."
            )

        if not 0 < self.similarity_threshold <= 1:
            raise ValueError(
                "similarity_threshold must be > 0 and <= 1."
            )

        if self.min_chunk_size <= 0:
            raise ValueError(
                "min_chunk_size must be > 0."
            )


@dataclass
class ChunkingResult:
    """Result returned by a chunking strategy."""

    chunks: list[Any] = field(default_factory=list)
    strategy: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def count(self) -> int:
        return len(self.chunks)