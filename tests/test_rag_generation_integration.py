import pytest

from app.models.gateway import ModelGateway
from app.rag.chunking.models import ChunkingConfig
from app.rag.chunking.recursive import RecursiveChunkingStrategy
from app.rag.context.builder import DefaultContextBuilder
from app.rag.embeddings.sentence_transformer import SentenceTransformerProvider
from app.rag.generation.models import RAGGenerationConfig
from app.rag.generation.service import RAGGenerationService
from app.rag.models import Document
from app.rag.prompting.builder import DefaultPromptBuilder
from app.rag.retrieval.bm25 import BM25RetrievalEngine
from app.rag.retrieval.dense import DenseRetrievalEngine
from app.rag.retrieval.hybrid import HybridRetrievalEngine
from app.rag.retrieval.models import RetrievalConfig
from app.rag.retrieval.pipeline import RetrievalRerankingPipeline
from app.rag.reranking.cross_encoder import CrossEncoderReranker
from app.rag.reranking.models import RerankingConfig
from app.rag.vectorstore.indexer import VectorIndexer
from app.rag.vectorstore.in_memory import InMemoryVectorStore


@pytest.mark.integration
def test_real_rag_generation_pipeline():
    document = Document(
        document_id="rag-demo",
        filename="company_policy.txt",
        content=(
            "The company provides employees with a professional "
            "development budget of 50000 rupees per year. "
            "Employees can use this budget for approved courses, "
            "certifications, conferences, and technical training.\n\n"

            "Employees must submit professional development requests "
            "to their manager before using the budget. "
            "Approved expenses are reimbursed after receipts are submitted.\n\n"

            "The company also provides employees with 20 days of "
            "paid annual leave. Leave requests should normally be "
            "submitted at least five working days in advance."
        ),
        content_type="text/plain",
    )

    # 1. Chunking
    chunker = RecursiveChunkingStrategy()

    chunking_result = chunker.chunk(
        document,
        ChunkingConfig(
            strategy="recursive",
            chunk_size=500,
            chunk_overlap=50,
        ),
    )

    assert chunking_result.count > 0

    chunks = chunking_result.chunks

    # 2. Embeddings
    embedding_provider = SentenceTransformerProvider(
        "BAAI/bge-small-en-v1.5"
    )

    # 3. Vector store
    vector_store = InMemoryVectorStore()

    indexer = VectorIndexer(
        embedding_provider=embedding_provider,
        vector_store=vector_store,
    )

    indexed_count = indexer.index_chunks(chunks)

    assert indexed_count == len(chunks)

    # 4. Dense + BM25 + Hybrid retrieval
    dense_engine = DenseRetrievalEngine(
        embedding_provider=embedding_provider,
        vector_store=vector_store,
    )

    bm25_engine = BM25RetrievalEngine(chunks)

    hybrid_engine = HybridRetrievalEngine(
        dense_engine=dense_engine,
        bm25_engine=bm25_engine,
    )

    # 5. Cross-encoder reranking
    reranker = CrossEncoderReranker(
        "cross-encoder/ms-marco-MiniLM-L-6-v2"
    )

    pipeline = RetrievalRerankingPipeline(
        retrieval_engine=hybrid_engine,
        reranker=reranker,
    )

    query = "How much money can an employee use for professional development?"

    reranking_result = pipeline.run(
        query=query,
        retrieval_config=RetrievalConfig(top_k=5),
        reranking_config=RerankingConfig(top_k=3),
    )

    assert reranking_result.count > 0

    # 6. Context building
    context_builder = DefaultContextBuilder(
        max_characters=6000,
        max_tokens=1500,
    )

    context_result = context_builder.build(reranking_result)

    assert context_result.count > 0
    assert context_result.text

    # 7. Prompt building
    prompt_builder = DefaultPromptBuilder()

    prompt_result = prompt_builder.build(
        query=query,
        context=context_result,
    )

    assert "CONTEXT:" in prompt_result.full_prompt
    assert "QUESTION:" in prompt_result.full_prompt
    assert query in prompt_result.full_prompt

    # 8. Real LLM generation
    gateway = ModelGateway()

    generation_service = RAGGenerationService(
        gateway=gateway,
    )

    generation_result = generation_service.generate(
        prompt=prompt_result,
        config=RAGGenerationConfig(
            provider="ollama",
            model="qwen3:4b",
            temperature=0.1,
            max_tokens=200,
            think=False,
        ),
    )

    print("\n" + "=" * 70)
    print("RAG QUERY")
    print("=" * 70)
    print(query)

    print("\n" + "=" * 70)
    print("RETRIEVED CONTEXT")
    print("=" * 70)
    print(context_result.text)

    print("\n" + "=" * 70)
    print("LLM ANSWER")
    print("=" * 70)
    print(generation_result.answer)

    print("\n" + "=" * 70)
    print("METADATA")
    print("=" * 70)
    print(generation_result.metadata)

    assert generation_result.answer
    assert "50000" in generation_result.answer.replace(",", "")
