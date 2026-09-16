from app.rag.embeddings.provider import EmbeddingProvider
from app.rag.models import DocumentChunk
from app.rag.vectorstore.base import VectorStore
from app.rag.vectorstore.models import VectorRecord


class VectorIndexer:
    """
    Converts document chunks into embeddings and stores them
    in a vector store.
    """

    def __init__(
        self,
        embedding_provider: EmbeddingProvider,
        vector_store: VectorStore,
    ) -> None:
        self._embedding_provider = embedding_provider
        self._vector_store = vector_store

    def index_chunks(
        self,
        chunks: list[DocumentChunk],
    ) -> int:
        """
        Embed and store document chunks.

        Returns the number of indexed chunks.
        """

        if not chunks:
            raise ValueError("chunks cannot be empty.")

        texts = [chunk.content for chunk in chunks]

        embeddings = self._embedding_provider.embed_batch(texts)

        if len(embeddings) != len(chunks):
            raise ValueError(
                "embedding count does not match chunk count."
            )

        records = [
            VectorRecord(
                record_id=chunk.chunk_id,
                chunk=chunk,
                embedding=embedding,
                metadata={
                    **chunk.metadata,
                    "embedding_model": (
                        self._embedding_provider.model_name
                    ),
                },
            )
            for chunk, embedding in zip(chunks, embeddings)
        ]

        self._vector_store.add(records)

        return len(records)