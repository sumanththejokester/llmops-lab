from dataclasses import dataclass


@dataclass(frozen=True)
class EmbeddingResult:
    """Result produced by an embedding model."""

    text: str
    embedding: list[float]
    model_name: str

    @property
    def dimensions(self) -> int:
        return len(self.embedding)