from app.rag.embeddings.provider import EmbeddingProvider
from app.rag.retrieval.base import RetrievalEngine
from app.rag.retrieval.models import RetrievalConfig, RetrievalResult
from app.rag.vectorstore.base import VectorStore


class DenseRetrievalEngine(RetrievalEngine):
    """
    Retrieves document chunks using dense vector similarity.
    """

    def __init__(
        self,
        embedding_provider: EmbeddingProvider,
        vector_store: VectorStore,
    ) -> None:
        self._embedding_provider = embedding_provider
        self._vector_store = vector_store

    def retrieve(
        self,
        query: str,
        config: RetrievalConfig | None = None,
    ) -> RetrievalResult:
        if not isinstance(query, str):
            raise TypeError("query must be a string.")

        if not query.strip():
            raise ValueError("query cannot be empty.")

        if config is None:
            config = RetrievalConfig()

        query_embedding = self._embedding_provider.embed(query)

        search_results = self._vector_store.search(
            query_embedding=query_embedding,
            top_k=config.top_k,
        )

        if config.similarity_threshold is not None:
            search_results = [
                result
                for result in search_results
                if result.score >= config.similarity_threshold
            ]

        chunks = [
            result.record.chunk
            for result in search_results
        ]

        scores = [
            result.score
            for result in search_results
        ]

        return RetrievalResult(
            query=query,
            chunks=chunks,
            scores=scores,
            metadata={
                "retrieval_strategy": "dense",
                "embedding_model": (
                    self._embedding_provider.model_name
                ),
                "top_k": config.top_k,
                "similarity_threshold": (
                    config.similarity_threshold
                ),
                "candidate_count": len(search_results),
            },
        )