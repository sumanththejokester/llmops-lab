import pytest

from app.models.gateway import ModelGateway

from app.rag.models import Document
from app.rag.service import RAGService, RAGServiceConfig

from app.rag.chunking.recursive import RecursiveChunkingStrategy
from app.rag.embeddings.sentence_transformer import (
    SentenceTransformerProvider,
)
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

from app.rag_evaluation.models import (
    RAGEvaluationCase,
    RAGEvaluationDataset,
)
from app.rag_evaluation.generation_evaluator import (
    RAGGenerationEvaluator,
)
from app.rag_evaluation.generation_runner import (
    RAGGenerationEvaluationRunner,
)
from app.rag_evaluation.llm_judge import RAGLLMJudge


@pytest.mark.integration
def test_real_rag_generation_evaluation():
    document = Document(
        document_id="generation-eval-document",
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
    # 5. Chunk document for BM25
    # ---------------------------------------------------------

    config = RAGServiceConfig.default()

    chunks = chunker.chunk(
        document,
        config.chunking,
    ).chunks

    bm25_engine = BM25RetrievalEngine(
        chunks=chunks,
    )

    # ---------------------------------------------------------
    # 6. Hybrid retrieval
    # ---------------------------------------------------------

    hybrid_engine = HybridRetrievalEngine(
        dense_engine=dense_engine,
        bm25_engine=bm25_engine,
    )

    # ---------------------------------------------------------
    # 7. Reranker
    # ---------------------------------------------------------

    reranker = CrossEncoderReranker(
        model_name="cross-encoder/ms-marco-MiniLM-L-6-v2",
    )

    # ---------------------------------------------------------
    # 8. Retrieval + reranking pipeline
    # ---------------------------------------------------------

    retrieval_pipeline = RetrievalRerankingPipeline(
        retrieval_engine=hybrid_engine,
        reranker=reranker,
    )

    # ---------------------------------------------------------
    # 9. Context
    # ---------------------------------------------------------

    context_builder = DefaultContextBuilder(
        max_characters=6000,
        max_tokens=1500,
    )

    # ---------------------------------------------------------
    # 10. Citations
    # ---------------------------------------------------------

    citation_builder = CitationBuilder()

    # ---------------------------------------------------------
    # 11. Prompt
    # ---------------------------------------------------------

    prompt_builder = DefaultPromptBuilder()

    # ---------------------------------------------------------
    # 12. Generation
    # ---------------------------------------------------------

    gateway = ModelGateway()

    generation_service = RAGGenerationService(
        gateway=gateway,
    )

    # ---------------------------------------------------------
    # 13. RAG service
    # ---------------------------------------------------------

    rag_service = RAGService(
        chunker=chunker,
        embedding_provider=embedding_provider,
        vector_store=vector_store,
        retrieval_pipeline=retrieval_pipeline,
        reranker=reranker,
        context_builder=context_builder,
        citation_builder=citation_builder,
        prompt_builder=prompt_builder,
        generation_service=generation_service,
        config=config,
    )

    # ---------------------------------------------------------
    # 14. Evaluation dataset
    # ---------------------------------------------------------

    dataset = RAGEvaluationDataset(
        dataset_id="company-policy-generation-v1",
        name="Company Policy Generation Evaluation",
        cases=[
            RAGEvaluationCase(
                case_id="professional-development-budget",
                question=(
                    "How much money can an employee use "
                    "for professional development?"
                ),
                expected_answer=(
                    "Employees can use 50000 rupees per year "
                    "for professional development."
                ),
                relevant_chunks=[
                    chunks[0].chunk_id,
                ],
            )
        ],
    )

    # ---------------------------------------------------------
    # 15. LLM judge
    # ---------------------------------------------------------

    judge = RAGLLMJudge(
        gateway=gateway,
        provider="ollama",
        model="qwen3:4b",
        temperature=0.0,
        max_tokens=500,
    )

    evaluator = RAGGenerationEvaluator(
        judge=judge,
    )

    # ---------------------------------------------------------
    # 16. Generation evaluation runner
    # ---------------------------------------------------------

    runner = RAGGenerationEvaluationRunner(
        evaluator=evaluator,
    )

    # ---------------------------------------------------------
    # 17. Generate answers using the real RAG service
    # ---------------------------------------------------------

    generated_answers = {}
    generated_contexts = {}

    for case in dataset.cases:
        rag_result = rag_service.ask(
            document=document,
            query=case.question,
        )

        generated_answers[case.case_id] = rag_result.answer

        context = rag_result.metadata.get(
            "context",
            "",
        )

        generated_contexts[case.case_id] = (
            [context]
            if isinstance(context, str) and context.strip()
            else []
        )

    # ---------------------------------------------------------
    # 18. Run generation evaluation
    # ---------------------------------------------------------

    run = runner.run(
        dataset=dataset,
        generated_answers=generated_answers,
        generated_contexts=generated_contexts,
    )

    # ---------------------------------------------------------
    # 18. Debug output
    # ---------------------------------------------------------

    print("\n=== RAG GENERATION EVALUATION ===")

    print(f"Run ID: {run.run_id}")
    print(f"Dataset: {run.dataset_id}")
    print(f"Judge: {run.judge_provider}/{run.judge_model}")

    print(f"Total cases: {run.total_cases}")
    print(f"Evaluated cases: {run.evaluated_cases}")
    print(f"Failed cases: {run.failed_cases}")

    for result in run.results:
        print("\n--- CASE ---")
        print(f"Case ID: {result.case_id}")

        print("\nQuestion:")
        print(result.question)

        print("\nGenerated Answer:")
        print(result.generated_answer)

        print("\nContext:")
        for item in result.context:
            print(item)

        if result.metrics:
            print("\nMetrics:")
            print(
                f"Answer Relevance: "
                f"{result.metrics.answer_relevance:.2f}"
            )
            print(
                f"Faithfulness: "
                f"{result.metrics.faithfulness:.2f}"
            )
            print(
                f"Correctness: "
                f"{result.metrics.correctness:.2f}"
            )

    print("\n--- SUMMARY ---")

    summary = run.summary()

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

    # ---------------------------------------------------------
    # 19. Assertions
    # ---------------------------------------------------------

    assert run.total_cases == 1
    assert run.evaluated_cases == 1
    assert run.failed_cases == 0

    assert len(run.results) == 1

    result = run.results[0]

    assert result.generated_answer
    assert result.context

    assert result.metrics is not None

    assert 0.0 <= result.metrics.answer_relevance <= 1.0
    assert 0.0 <= result.metrics.faithfulness <= 1.0
    assert 0.0 <= result.metrics.correctness <= 1.0

    assert summary.evaluated_cases == 1