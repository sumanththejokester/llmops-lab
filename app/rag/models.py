from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class Document:
    """Represents a document ingested into the RAG system."""

    document_id: str
    filename: str
    content: str
    content_type: str
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    def __post_init__(self) -> None:
        if not self.document_id:
            raise ValueError("document_id cannot be empty.")

        if not self.filename:
            raise ValueError("filename cannot be empty.")

        if not isinstance(self.content, str):
            raise TypeError("content must be a string.")

        if not self.content.strip():
            raise ValueError("content cannot be empty.")

        if not self.content_type:
            raise ValueError("content_type cannot be empty.")


@dataclass
class DocumentChunk:
    """Represents one chunk produced from an ingested document."""

    chunk_id: str
    document_id: str
    content: str
    chunk_index: int
    start_char: int | None = None
    end_char: int | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.chunk_id:
            raise ValueError("chunk_id cannot be empty.")

        if not self.document_id:
            raise ValueError("document_id cannot be empty.")

        if not isinstance(self.content, str):
            raise TypeError("content must be a string.")

        if not self.content.strip():
            raise ValueError("content cannot be empty.")

        if self.chunk_index < 0:
            raise ValueError("chunk_index must be >= 0.")

        if self.start_char is not None and self.start_char < 0:
            raise ValueError("start_char must be >= 0.")

        if self.end_char is not None and self.end_char < 0:
            raise ValueError("end_char must be >= 0.")

        if (
            self.start_char is not None
            and self.end_char is not None
            and self.end_char < self.start_char
        ):
            raise ValueError(
                "end_char must be >= start_char."
            )


@dataclass
class EmbeddedChunk:
    """Represents a document chunk together with its embedding."""

    chunk: DocumentChunk
    embedding: list[float]
    embedding_model: str

    def __post_init__(self) -> None:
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

        if not self.embedding_model:
            raise ValueError(
                "embedding_model cannot be empty."
            )


@dataclass
class RetrievedChunk:
    """Represents a chunk returned by similarity search."""

    chunk: DocumentChunk
    score: float
    rank: int
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.score, (int, float)):
            raise TypeError("score must be numeric.")

        if self.rank < 1:
            raise ValueError("rank must be >= 1.")