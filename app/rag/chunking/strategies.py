from abc import ABC, abstractmethod

from app.rag.chunking.models import ChunkingConfig, ChunkingResult
from app.rag.models import Document


class ChunkingStrategy(ABC):
    """Interface implemented by all chunking strategies."""

    @abstractmethod
    def chunk(
        self,
        document: Document,
        config: ChunkingConfig,
    ) -> ChunkingResult:
        """Split a document into chunks."""
        raise NotImplementedError