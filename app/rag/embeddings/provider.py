from abc import ABC, abstractmethod


class EmbeddingProvider(ABC):
    """Interface implemented by embedding providers."""

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Return the embedding model name."""
        raise NotImplementedError

    @property
    @abstractmethod
    def dimensions(self) -> int:
        """Return the embedding vector dimensions."""
        raise NotImplementedError

    @abstractmethod
    def embed(self, text: str) -> list[float]:
        """Generate an embedding for one piece of text."""
        raise NotImplementedError

    @abstractmethod
    def embed_batch(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        """Generate embeddings for multiple pieces of text."""
        raise NotImplementedError