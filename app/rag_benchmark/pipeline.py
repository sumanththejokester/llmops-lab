from __future__ import annotations

from app.rag.context.builder import DefaultContextBuilder
from app.core.config import settings
from app.rag.citations.builder import CitationBuilder
from app.rag.generation.service import RAGGenerationService
from app.rag.prompting.builder import DefaultPromptBuilder
from app.rag.reranking.cross_encoder import CrossEncoderReranker
from app.rag.retrieval.bm25 import BM25RetrievalEngine
from app.rag.retrieval.dense import DenseRetrievalEngine
from app.rag.retrieval.hybrid import HybridRetrievalEngine
from app.rag.retrieval.pipeline import RetrievalRerankingPipeline
from app.rag.vectorstore.in_memory import InMemoryVectorStore
from app.rag.vectorstore.indexer import VectorIndexer
from app.models.factory import build_model_gateway
from app.rag_evaluation.generation_evaluator import (
    RAGGenerationEvaluator,
)
from app.rag_evaluation.llm_judge import RAGLLMJudge


class RAGBenchmarkPipeline:
    """
    Shared infrastructure used by all benchmark models.
    """

    def __init__(
        self,
        retrieval_pipeline,
        context_builder,
        citation_builder,
        prompt_builder,
        generation_service,
        generation_evaluator,
        gateway,
    ) -> None:
        self.retrieval_pipeline = retrieval_pipeline
        self.context_builder = context_builder
        self.citation_builder = citation_builder
        self.prompt_builder = prompt_builder
        self.generation_service = generation_service
        self.generation_evaluator = generation_evaluator
        self.gateway = gateway


def build_rag_benchmark_pipeline(
    chunks,
    *,
    judge_provider: str = settings.default_provider,
    judge_model: str = settings.default_model,
    gateway=None,
) -> RAGBenchmarkPipeline:
    """
    Build the shared RAG infrastructure for benchmarking.

    The retrieval and evaluation infrastructure is shared across
    generation models. Only the generation configuration changes.
    """

    if not chunks:
        raise ValueError("chunks cannot be empty.")

    # ---------------------------------------------------------
    # 1. EMBEDDINGS
    # ---------------------------------------------------------

    from app.rag.embeddings.sentence_transformer import (
        SentenceTransformerProvider,
    )

    embedding_provider = SentenceTransformerProvider()

    # ---------------------------------------------------------
    # 2. VECTOR STORE
    # ---------------------------------------------------------

    vector_store = InMemoryVectorStore()

    indexer = VectorIndexer(
        embedding_provider=embedding_provider,
        vector_store=vector_store,
    )

    indexer.index_chunks(chunks)

    # ---------------------------------------------------------
    # 3. RETRIEVAL
    # ---------------------------------------------------------

    dense_engine = DenseRetrievalEngine(
        embedding_provider=embedding_provider,
        vector_store=vector_store,
    )

    bm25_engine = BM25RetrievalEngine(
        chunks=chunks,
    )

    hybrid_engine = HybridRetrievalEngine(
        dense_engine=dense_engine,
        bm25_engine=bm25_engine,
    )

    # ---------------------------------------------------------
    # 4. RERANKING
    # ---------------------------------------------------------

    reranker = CrossEncoderReranker()

    retrieval_pipeline = RetrievalRerankingPipeline(
        retrieval_engine=hybrid_engine,
        reranker=reranker,
    )

    # ---------------------------------------------------------
    # 5. CONTEXT / CITATIONS / PROMPT
    # ---------------------------------------------------------

    context_builder = DefaultContextBuilder()
    citation_builder = CitationBuilder()
    prompt_builder = DefaultPromptBuilder()

    # ---------------------------------------------------------
    # 6. GATEWAY / GENERATION
    # ---------------------------------------------------------

    gateway = gateway or build_model_gateway()

    generation_service = RAGGenerationService(
        gateway=gateway,
    )

    # ---------------------------------------------------------
    # 7. LLM JUDGE
    # ---------------------------------------------------------

    judge = RAGLLMJudge(
        gateway=gateway,
        provider=judge_provider,
        model=judge_model,
        temperature=0.0,
        max_tokens=500,
    )

    generation_evaluator = RAGGenerationEvaluator(
        judge=judge,
    )

    return RAGBenchmarkPipeline(
        retrieval_pipeline=retrieval_pipeline,
        context_builder=context_builder,
        citation_builder=citation_builder,
        prompt_builder=prompt_builder,
        generation_service=generation_service,
        generation_evaluator=generation_evaluator,
        gateway=gateway,
    )
