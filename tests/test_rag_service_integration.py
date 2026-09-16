import pytest

from app.models.gateway import ModelGateway

from app.rag.models import Document
from app.rag.service import RAGService, RAGServiceConfig

from app.rag.chunking.recursive import RecursiveChunkingStrategy
from app.rag.embeddings.sentence_transformer import SentenceTransformerProvider
from app.rag.vectorstore.in_memory import InMemoryVectorStore

from app.rag.retrieval.dense import DenseRetrievalEngine
from app.rag.retrieval.bm25 import BM25RetrievalEngine
from app.rag.retrieval.hybrid import HybridRetrievalEngine
from app.rag.retrieval.pipeline import RetrievalRerankingPipeline

from app.rag.reranking.cross_encoder import CrossEncoderReranker

from app.rag.context.builder import DefaultContextBuilder
from app.rag.citations.builder import CitationBuilder
from app.rag.prompting.builder import DefaultPromptBuilder
from app.rag.generation.service import RAGGenerationService


def build_rag_service():
    """Build the complete real local RAG pipeline."""

    # ---------------------------------------------------------
    # 1. Chunking
    # ---------------------------------------------------------

    chunker = RecursiveChunkingStrategy()

    # ---------------------------------------------------------
    # 2. Embeddings
    # ---------------------------------------------------------

    embedding_provider = SentenceTransformerProvider(
        model_name="BAAI/bge-small-en-v1.5",
    )

    # ---------------------------------------------------------
    # 3. Vector store
    # ---------------------------------------------------------

    vector_store = InMemoryVectorStore()

    # ---------------------------------------------------------
    # 4. Dense retrieval
    # ---------------------------------------------------------

    dense_engine = DenseRetrievalEngine(
        embedding_provider=embedding_provider,
        vector_store=vector_store,
    )

    # ---------------------------------------------------------
    # 5. BM25 retrieval
    #
    # BM25 needs the document chunks, so it will be created
    # inside the test after the document has been chunked.
    # ---------------------------------------------------------

    # ---------------------------------------------------------
    # 6. Reranker
    # ---------------------------------------------------------

    reranker = CrossEncoderReranker(
        model_name="cross-encoder/ms-marco-MiniLM-L-6-v2",
    )

    # ---------------------------------------------------------
    # 7. Context
    # ---------------------------------------------------------

    context_builder = DefaultContextBuilder(
        max_characters=6000,
        max_tokens=1500,
    )

    # ---------------------------------------------------------
    # 8. Citations
    # ---------------------------------------------------------

    citation_builder = CitationBuilder()

    # ---------------------------------------------------------
    # 9. Prompt
    # ---------------------------------------------------------

    prompt_builder = DefaultPromptBuilder()

    # ---------------------------------------------------------
    # 10. Generation
    # ---------------------------------------------------------

    gateway = ModelGateway()

    generation_service = RAGGenerationService(
        gateway=gateway,
    )

    # ---------------------------------------------------------
    # The BM25 engine and hybrid engine are created later
    # because BM25 requires the document chunks.
    # ---------------------------------------------------------

    return {
        "chunker": chunker,
        "embedding_provider": embedding_provider,
        "vector_store": vector_store,
        "dense_engine": dense_engine,
        "reranker": reranker,
        "context_builder": context_builder,
        "citation_builder": citation_builder,
        "prompt_builder": prompt_builder,
        "generation_service": generation_service,
    }


@pytest.mark.integration
def test_rag_service_end_to_end():
    document = Document(
        document_id="rag-demo-document",
        filename="company_policy.txt",
        content=(
            "The company provides employees with a professional "
            "development budget of 50000 rupees per year. Employees "
            "can use this budget for approved courses, certifications, "
            "conferences, and technical training. Employees must submit "
            "requests to their manager and receive reimbursement after "
            "submitting receipts.\n\n"
            "Employees receive 20 days of annual leave. Leave requests "
            "should be submitted at least 5 working days in advance."
        ),
        content_type="text/plain",
    )

    components = build_rag_service()

    chunker = components["chunker"]

    # ---------------------------------------------------------
    # Chunk the document first.
    # ---------------------------------------------------------

    chunking_result = chunker.chunk(
        document,
        RAGServiceConfig.default().chunking,
    )

    chunks = chunking_result.chunks

    assert chunks

    # ---------------------------------------------------------
    # Create BM25 using the document chunks.
    # ---------------------------------------------------------

    bm25_engine = BM25RetrievalEngine(
        chunks=chunks,
    )

    # ---------------------------------------------------------
    # Hybrid retrieval
    # ---------------------------------------------------------

    hybrid_engine = HybridRetrievalEngine(
        dense_engine=components["dense_engine"],
        bm25_engine=bm25_engine,
    )

    # ---------------------------------------------------------
    # Retrieval + reranking pipeline
    # ---------------------------------------------------------

    retrieval_pipeline = RetrievalRerankingPipeline(
        retrieval_engine=hybrid_engine,
        reranker=components["reranker"],
    )

    # ---------------------------------------------------------
    # Build RAG service
    # ---------------------------------------------------------

    config = RAGServiceConfig.default()

    service = RAGService(
        chunker=chunker,
        embedding_provider=components["embedding_provider"],
        vector_store=components["vector_store"],
        retrieval_pipeline=retrieval_pipeline,
        reranker=components["reranker"],
        context_builder=components["context_builder"],
        citation_builder=components["citation_builder"],
        prompt_builder=components["prompt_builder"],
        generation_service=components["generation_service"],
        config=config,
    )

    # ---------------------------------------------------------
    # Ask the question
    # ---------------------------------------------------------

    result = service.ask(
        document=document,
        query=(
            "How much money can an employee use "
            "for professional development?"
        ),
    )

    # ---------------------------------------------------------
    # Debug output
    # ---------------------------------------------------------

    print("\n--- RAG ANSWER ---")
    print(result.answer)

    print("\n--- MODEL ---")
    print(result.model)

    print("\n--- PROVIDER ---")
    print(result.provider)

    print("\n--- CITATIONS ---")

    for citation in result.citations:
        print(
            f"{citation.citation_id}: "
            f"chunk={citation.chunk_id}, "
            f"source={citation.source}, "
            f"page={citation.page}"
        )

    print("\n--- METADATA ---")
    print(result.metadata)

    # ---------------------------------------------------------
    # Assertions
    # ---------------------------------------------------------

    assert result.answer

    assert "50000" in result.answer.replace(",", "")

    assert result.model == "qwen3:4b"

    assert result.provider == "ollama"

    assert result.citations

    assert any(
        citation.chunk_id
        for citation in result.citations
    )

    assert result.metadata["query"] == (
        "How much money can an employee use "
        "for professional development?"
    )

    assert result.metadata["document_id"] == (
        "rag-demo-document"
    )

    assert result.metadata["filename"] == (
        "company_policy.txt"
    )

    assert result.metadata["retrieved_chunks"] > 0

    assert result.metadata["context_items"] > 0