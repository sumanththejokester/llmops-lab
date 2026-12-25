from dataclasses import dataclass
import hashlib

from app.rag.chunking.models import ChunkingConfig
from app.rag.context.builder import DefaultContextBuilder
from app.rag.generation.models import RAGGenerationConfig
from app.rag.retrieval.models import RetrievalConfig
from app.rag.reranking.models import RerankingConfig
from app.rag.models import Document
from app.rag.vectorstore.indexer import VectorIndexer
from app.rag.vectorstore.persistent_indexer import PersistentDocumentIndexer
from app.core.coordination import CacheCoordinator, CoordinationBackend
from app.rag.reranking.models import RerankedChunk, RerankingResult
from app.core.config import settings

@dataclass
class RAGServiceConfig:
    """Configuration for the end-to-end RAG service."""

    chunking: ChunkingConfig
    retrieval: RetrievalConfig
    reranking: RerankingConfig
    generation: RAGGenerationConfig
    context_builder: DefaultContextBuilder

    def __post_init__(self):
        if not isinstance(self.chunking, ChunkingConfig):
            raise TypeError("chunking must be a ChunkingConfig")

        if not isinstance(self.retrieval, RetrievalConfig):
            raise TypeError("retrieval must be a RetrievalConfig")

        if not isinstance(self.reranking, RerankingConfig):
            raise TypeError("reranking must be a RerankingConfig")

        if not isinstance(self.generation, RAGGenerationConfig):
            raise TypeError("generation must be a RAGGenerationConfig")

        if not isinstance(self.context_builder, DefaultContextBuilder):
            raise TypeError("context_builder must be a DefaultContextBuilder")

    @classmethod
    def default(cls) -> "RAGServiceConfig":
        """Create the default configuration for the local RAG pipeline."""

        return cls(
            chunking=ChunkingConfig(),
            retrieval=RetrievalConfig(),
            reranking=RerankingConfig(),
            generation=RAGGenerationConfig(),
            context_builder=DefaultContextBuilder(),
        )


class RAGService:
    """Orchestrates the complete document-question-answering pipeline."""

    def __init__(
        self,
        *,
        chunker,
        embedding_provider,
        vector_store,
        retrieval_pipeline,
        reranker,
        context_builder,
        citation_builder,
        prompt_builder,
        generation_service,
        config: RAGServiceConfig | None = None,
        document_repository=None,
        coordination_backend: CoordinationBackend | None = None,
    ):
        self.chunker = chunker
        self.embedding_provider = embedding_provider
        self.vector_store = vector_store
        self.retrieval_pipeline = retrieval_pipeline
        self.reranker = reranker
        self.context_builder = context_builder
        self.citation_builder = citation_builder
        self.prompt_builder = prompt_builder
        self.generation_service = generation_service
        self.config = config or RAGServiceConfig.default()
        self._prepared_document_id: str | None = None
        self.document_repository = document_repository
        self.coordination_backend = coordination_backend
        self.retrieval_cache = (
            CacheCoordinator(
                coordination_backend,
                ttl_seconds=settings.retrieval_cache_ttl_seconds,
                lock_seconds=settings.cache_lock_seconds,
                wait_seconds=settings.cache_lock_wait_seconds,
                fail_open=settings.cache_failure_mode == "compute_through",
            )
            if coordination_backend is not None else None
        )
        self.persistent_indexer = (
            PersistentDocumentIndexer(
                self.chunker,
                (config or RAGServiceConfig.default()).chunking,
                self.embedding_provider,
                self.vector_store,
                document_repository,
                self.retrieval_cache,
            )
            if document_repository is not None else None
        )
        
        
    def prepare_document(
        self,
        document: Document,
    ):
        """Prepare and index a document for subsequent queries."""

        if not isinstance(document, Document):
            raise TypeError("document must be a Document")

        if self._prepared_document_id == document.document_id:
            return None

        result = self._prepare_document(document)
        self._prepared_document_id = document.document_id
        if hasattr(self.vector_store, "set_scope"):
            self.vector_store.set_scope(document.document_id)

        return result
    
    def _prepare_document(self, document: Document):
        if not isinstance(document, Document):
            raise TypeError("document must be a Document")

        chunking_result = self.chunker.chunk(
            document,
            self.config.chunking,
        )

        chunks = chunking_result.chunks

        if self.persistent_indexer is not None:
            index_result = self.persistent_indexer.index(document)
        else:
            if hasattr(self.vector_store, "clear"):
                self.vector_store.clear()
            indexer = VectorIndexer(
                embedding_provider=self.embedding_provider,
                vector_store=self.vector_store,
            )
            index_result = indexer.index_chunks(chunks)

        if hasattr(self.retrieval_pipeline, "set_chunks"):
            self.retrieval_pipeline.set_chunks(chunks)

        return chunks, index_result
    
    def _retrieve_context(self, query: str):
        """Retrieve and rerank relevant chunks for a query."""

        if not isinstance(query, str):
            raise TypeError("query must be a string")

        query = query.strip()

        if not query:
            raise ValueError("query cannot be empty")

        # PostgreSQL is authoritative for index generation state.  A vector
        # written during an interrupted replacement must never become
        # queryable merely because Qdrant contains a point.
        if self.document_repository is not None and self._prepared_document_id:
            manifest = self.document_repository.get(self._prepared_document_id)
            if manifest is None or manifest.index_status != "ready":
                raise RuntimeError(
                    f"Document '{self._prepared_document_id}' is not ready for retrieval."
                )

        def compute():
            result = self.retrieval_pipeline.run(
                query=query,
                retrieval_config=self.config.retrieval,
                reranking_config=self.config.reranking,
            )
            return {
                "query": result.query,
                "chunks": [
                    {
                        "chunk": {
                            "chunk_id": item.chunk.chunk_id,
                            "document_id": item.chunk.document_id,
                            "content": item.chunk.content,
                            "chunk_index": item.chunk.chunk_index,
                            "start_char": item.chunk.start_char,
                            "end_char": item.chunk.end_char,
                            "metadata": item.chunk.metadata,
                        },
                        "score": item.score,
                        "rank": item.rank,
                        "metadata": item.metadata,
                    }
                    for item in result.chunks
                ],
                "metadata": result.metadata,
            }

        if self.retrieval_cache is None or self._prepared_document_id is None:
            return self.retrieval_pipeline.run(
                query=query,
                retrieval_config=self.config.retrieval,
                reranking_config=self.config.reranking,
            )

        query_signature = hashlib.sha256(
            f"{query}|{self.config.retrieval.top_k}|"
            f"{self.config.retrieval.similarity_threshold}|"
            f"{self.config.reranking.top_k}|{self.config.reranking.score_threshold}"
            .encode("utf-8")
        ).hexdigest()
        key = f"retrieval:{self._prepared_document_id}:{query_signature}"
        payload, _ = self.retrieval_cache.get_or_compute(key, compute)
        from app.rag.models import DocumentChunk
        return RerankingResult(
            query=payload["query"],
            chunks=[
                RerankedChunk(
                    chunk=DocumentChunk(**item["chunk"]),
                    score=item["score"],
                    rank=item["rank"],
                    metadata=item["metadata"],
                )
                for item in payload["chunks"]
            ],
            metadata=payload["metadata"],
        )
    
    def _build_prompt(
        self,
        query: str,
        reranked_result,
        conversation_history: list[dict[str, str]] | None = None,
    ):
        """Build context, citations, and the final generation prompt."""

        context_result = self.context_builder.build(
            reranked_result,
        )

        citation_result = self.citation_builder.build(
            context_result,
        )

        prompt_result = self.prompt_builder.build(
            query=query,
            context=context_result,
            conversation_history=conversation_history,
        )

        return context_result, citation_result, prompt_result
    
    def ask(
        self,
        document: Document,
        query: str,
        conversation_history: list[dict[str, str]] | None = None,
        generation_config: RAGGenerationConfig | None = None,
    ):
        """Run the complete RAG pipeline for a document question."""

        if not isinstance(document, Document):
            raise TypeError("document must be a Document")

        if not isinstance(query, str):
            raise TypeError("query must be a string")

        query = query.strip()

        if not query:
            raise ValueError("query cannot be empty")

        # 1. Prepare document
        # self._prepare_document(document)

        # 2. Retrieve and rerank
        reranked_result = self._retrieve_context(query)

        # 3. Build context, citations, and prompt
        context_result, citation_result, prompt_result = self._build_prompt(
            query,
            reranked_result,
            conversation_history=conversation_history,
        )

        # 4. Generate answer
        generation_result = self.generation_service.generate(
            prompt_result,
            config=generation_config or self.config.generation,
        )

        # 5. Attach citations to the generation result
        generation_result.citations = citation_result.citations

        # Preserve useful pipeline metadata
        generation_result.metadata.update(
            {
                "query": query,
                "document_id": document.document_id,
                "filename": document.filename,
                "retrieved_chunks": len(reranked_result.chunks),
                "context_items": context_result.count,
                "context": context_result.text,
            }
        )

        return generation_result
