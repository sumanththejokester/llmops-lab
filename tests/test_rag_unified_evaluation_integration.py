from __future__ import annotations

import pytest

from app.models.gateway import ModelGateway

from app.rag.chunking.models import ChunkingConfig
from app.rag.chunking.recursive import (
    RecursiveChunkingStrategy,
)
from app.rag.context.builder import DefaultContextBuilder
from app.rag.citations.builder import CitationBuilder
from app.rag.embeddings.sentence_transformer import (
    SentenceTransformerProvider,
)
from app.rag.generation.models import RAGGenerationConfig
from app.rag.generation.service import RAGGenerationService
from app.rag.models import Document
from app.rag.prompting.builder import DefaultPromptBuilder
from app.rag.reranking.cross_encoder import CrossEncoderReranker
from app.rag.reranking.models import RerankingConfig
from app.rag.retrieval.bm25 import BM25RetrievalEngine
from app.rag.retrieval.dense import DenseRetrievalEngine
from app.rag.retrieval.hybrid import HybridRetrievalEngine
from app.rag.retrieval.models import RetrievalConfig
from app.rag.retrieval.pipeline import RetrievalRerankingPipeline
from app.rag.vectorstore.in_memory import InMemoryVectorStore
from app.rag.vectorstore.indexer import VectorIndexer

from app.rag_evaluation.generation_evaluator import (
    RAGGenerationEvaluator,
)
from app.rag_evaluation.generation_models import (
    RAGGenerationEvaluationResult,
)
from app.rag_evaluation.llm_judge import RAGLLMJudge
from app.rag_evaluation.models import (
    RAGEvaluationCase,
    RAGEvaluationDataset,
)
from app.rag_evaluation.unified_models import (
    RAGUnifiedEvaluationResult,
)
from app.rag_evaluation.unified_runner import (
    RAGUnifiedEvaluationRunner,
)


@pytest.mark.integration
def test_real_unified_rag_evaluation():
    """
    Run the complete RAG pipeline once and evaluate both
    retrieval quality and generation quality.
    """

    # ---------------------------------------------------------
    # 1. DOCUMENT
    # ---------------------------------------------------------

    document = Document(
        document_id="company-policy-unified",
        filename="company_policy.txt",
        content=(
            "The company provides employees with a "
            "professional development budget of 50000 "
            "rupees per year. Employees can use this "
            "budget for approved courses, certifications, "
            "conferences, and technical training. "
            "Employees must submit requests to their "
            "manager and receive reimbursement after "
            "submitting receipts.\n\n"
            "Employees receive 20 days of annual leave. "
            "Leave requests should be submitted at least "
            "5 working days in advance."
        ),
        content_type="text/plain",
    )

    # ---------------------------------------------------------
    # 2. CHUNKING
    # ---------------------------------------------------------

    chunker = RecursiveChunkingStrategy()

    chunking_result = chunker.chunk(
        document,
        ChunkingConfig(
            chunk_size=500,
        ),
    )

    chunks = chunking_result.chunks

    assert chunks

    # ---------------------------------------------------------
    # 3. EMBEDDINGS
    # ---------------------------------------------------------

    embedding_provider = SentenceTransformerProvider()

    # ---------------------------------------------------------
    # 4. VECTOR STORE
    # ---------------------------------------------------------

    vector_store = InMemoryVectorStore()

    indexer = VectorIndexer(
        embedding_provider=embedding_provider,
        vector_store=vector_store,
    )

    indexer.index_chunks(chunks)

    # ---------------------------------------------------------
    # 5. RETRIEVAL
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
    # 6. RERANKING
    # ---------------------------------------------------------

    reranker = CrossEncoderReranker()

    retrieval_pipeline = RetrievalRerankingPipeline(
        retrieval_engine=hybrid_engine,
        reranker=reranker,
    )

    # ---------------------------------------------------------
    # 7. CONTEXT / CITATIONS / PROMPT
    # ---------------------------------------------------------

    context_builder = DefaultContextBuilder()

    citation_builder = CitationBuilder()

    prompt_builder = DefaultPromptBuilder()

    # ---------------------------------------------------------
    # 8. GENERATION
    # ---------------------------------------------------------

    gateway = ModelGateway()

    generation_service = RAGGenerationService(
        gateway=gateway,
    )

    generation_config = RAGGenerationConfig(
        provider="ollama",
        model="qwen3:4b",
        temperature=0.2,
        max_tokens=500,
        think=False,
    )

    # ---------------------------------------------------------
    # 9. LLM JUDGE
    # ---------------------------------------------------------

    judge = RAGLLMJudge(
        gateway=gateway,
        provider="ollama",
        model="qwen3:4b",
        temperature=0.0,
        max_tokens=500,
    )

    generation_evaluator = RAGGenerationEvaluator(
        judge=judge,
    )

    # ---------------------------------------------------------
    # 10. UNIFIED RUNNER
    # ---------------------------------------------------------

    runner = RAGUnifiedEvaluationRunner(
        retrieval_pipeline=retrieval_pipeline,
        context_builder=context_builder,
        citation_builder=citation_builder,
        prompt_builder=prompt_builder,
        generation_service=generation_service,
        generation_evaluator=generation_evaluator,
    )

    # ---------------------------------------------------------
    # 11. EVALUATION DATASET
    # ---------------------------------------------------------

    # The relevant chunk is determined after chunking so that
    # the ground-truth ID corresponds to the actual document.

    relevant_chunk_id = chunks[0].chunk_id

    dataset = RAGEvaluationDataset(
        dataset_id="company-policy-unified-v1",
        name="Company Policy Unified Evaluation",
        cases=[
            RAGEvaluationCase(
                case_id="professional-development-budget",
                question=(
                    "How much money can an employee "
                    "use for professional development?"
                ),
                expected_answer=(
                    "Employees can use 50000 rupees "
                    "per year for professional "
                    "development."
                ),
                relevant_chunks=[
                    relevant_chunk_id,
                ],
            ),
        ],
    )

    # ---------------------------------------------------------
    # 12. RUN UNIFIED EVALUATION
    # ---------------------------------------------------------

    run = runner.run(
        dataset=dataset,
        retrieval_config=RetrievalConfig(
            top_k=5,
        ),
        reranking_config=RerankingConfig(
            top_k=3,
        ),
    )

    # ---------------------------------------------------------
    # 13. PRINT REPORT
    # ---------------------------------------------------------

    summary = run.summary()

    print()
    print("=== UNIFIED RAG EVALUATION ===")
    print(f"Run ID: {run.run_id}")
    print(f"Dataset: {run.dataset_id}")
    print(
        f"Judge: "
        f"{run.judge_provider}/{run.judge_model}"
    )
    print(
        f"Total cases: {summary.total_cases}"
    )
    print(
        f"Evaluated cases: "
        f"{summary.evaluated_cases}"
    )
    print(
        f"Failed cases: "
        f"{summary.failed_cases}"
    )

    print()
    print("--- Retrieval ---")
    print(
        f"Recall@{summary.total_cases}: "
        f"{summary.recall_at_k:.2f}"
    )
    print(
        f"Precision@K: "
        f"{summary.precision_at_k:.2f}"
    )
    print(
        f"MRR: "
        f"{summary.reciprocal_rank:.2f}"
    )

    print()
    print("--- Generation ---")
    print(
        f"Answer Relevance: "
        f"{summary.answer_relevance:.2f}"
    )
    print(
        f"Faithfulness: "
        f"{summary.faithfulness:.2f}"
    )
    print(
        f"Correctness: "
        f"{summary.correctness:.2f}"
    )

    for result in run.results:
        print()
        print(
            f"Case: {result.case_id}"
        )
        print(
            f"Question: {result.question}"
        )
        print(
            f"Retrieved chunks: "
            f"{result.retrieved_chunks}"
        )
        print(
            f"Relevant chunks: "
            f"{result.relevant_chunks}"
        )
        print(
            f"Generated answer: "
            f"{result.generated_answer}"
        )
        print(
            "Retrieval metrics:"
        )
        print(
            f"  Recall@K: "
            f"{result.retrieval_metrics.recall_at_k:.2f}"
        )
        print(
            f"  Precision@K: "
            f"{result.retrieval_metrics.precision_at_k:.2f}"
        )
        print(
            f"  MRR: "
            f"{result.retrieval_metrics.reciprocal_rank:.2f}"
        )
        print(
            "Generation metrics:"
        )
        print(
            f"  Relevance: "
            f"{result.generation_metrics.answer_relevance:.2f}"
        )
        print(
            f"  Faithfulness: "
            f"{result.generation_metrics.faithfulness:.2f}"
        )
        print(
            f"  Correctness: "
            f"{result.generation_metrics.correctness:.2f}"
        )

    # ---------------------------------------------------------
    # 14. ASSERTIONS
    # ---------------------------------------------------------

    assert summary.total_cases == 1
    assert summary.evaluated_cases == 1
    assert summary.failed_cases == 0

    assert len(run.results) == 1

    result = run.results[0]

    assert isinstance(
        result,
        RAGUnifiedEvaluationResult,
    )

    assert result.case_id == (
        "professional-development-budget"
    )

    assert result.retrieved_chunks

    assert result.relevant_chunks

    assert result.generated_answer.strip()

    assert result.context

    assert 0.0 <= (
        result.retrieval_metrics.recall_at_k
    ) <= 1.0

    assert 0.0 <= (
        result.retrieval_metrics.precision_at_k
    ) <= 1.0

    assert 0.0 <= (
        result.retrieval_metrics.reciprocal_rank
    ) <= 1.0

    assert 0.0 <= (
        result.generation_metrics.answer_relevance
    ) <= 1.0

    assert 0.0 <= (
        result.generation_metrics.faithfulness
    ) <= 1.0

    assert 0.0 <= (
        result.generation_metrics.correctness
    ) <= 1.0