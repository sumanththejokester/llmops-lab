from app.rag.embeddings.sentence_transformer import (
    SentenceTransformerProvider,
)
from app.rag.models import DocumentChunk
from app.rag.retrieval.bm25 import BM25RetrievalEngine
from app.rag.retrieval.dense import DenseRetrievalEngine
from app.rag.retrieval.hybrid import HybridRetrievalEngine
from app.rag.retrieval.models import RetrievalConfig
from app.rag.vectorstore.in_memory import InMemoryVectorStore
from app.rag.vectorstore.indexer import VectorIndexer
from app.rag_evaluation.models import RAGEvaluationCase
from app.rag_evaluation.retrieval_evaluator import (
    RAGRetrievalEvaluator,
)


def test_real_dense_retrieval_evaluation():
    embedding_provider = SentenceTransformerProvider(
        model_name="BAAI/bge-small-en-v1.5"
    )

    vector_store = InMemoryVectorStore()

    chunks = [
        DocumentChunk(
            chunk_id="security-1",
            document_id="doc-1",
            content=(
                "Employees must use multi-factor authentication "
                "to protect their company accounts."
            ),
            chunk_index=0,
        ),
        DocumentChunk(
            chunk_id="security-2",
            document_id="doc-1",
            content=(
                "Company systems require strong passwords and "
                "regular security verification."
            ),
            chunk_index=1,
        ),
        DocumentChunk(
            chunk_id="finance-1",
            document_id="doc-1",
            content=(
                "The finance department prepares monthly revenue "
                "and expense reports."
            ),
            chunk_index=2,
        ),
        DocumentChunk(
            chunk_id="hr-1",
            document_id="doc-1",
            content=(
                "Employees can request vacation leave through "
                "the human resources portal."
            ),
            chunk_index=3,
        ),
    ]

    indexer = VectorIndexer(
        embedding_provider=embedding_provider,
        vector_store=vector_store,
    )

    indexed_count = indexer.index_chunks(chunks)

    assert indexed_count == 4

    retrieval_engine = DenseRetrievalEngine(
        embedding_provider=embedding_provider,
        vector_store=vector_store,
    )

    evaluator = RAGRetrievalEvaluator(
        retrieval_engine=retrieval_engine,
    )

    case = RAGEvaluationCase(
        case_id="security-001",
        question=(
            "How does the company protect employee accounts?"
        ),
        expected_answer=(
            "The company protects employee accounts using "
            "multi-factor authentication and strong passwords."
        ),
        relevant_chunks=[
            "security-1",
            "security-2",
        ],
    )

    result = evaluator.evaluate_case(
        case,
        k=3,
    )

    assert result.case_id == "security-001"

    assert result.retrieved_chunks

    assert result.metrics.k == 3

    assert 0.0 <= result.metrics.recall_at_k <= 1.0
    assert 0.0 <= result.metrics.precision_at_k <= 1.0
    assert 0.0 <= result.metrics.reciprocal_rank <= 1.0

    assert "security-1" in result.retrieved_chunks

    assert result.metrics.recall_at_k > 0.0

    assert result.metrics.reciprocal_rank > 0.0


def test_real_dense_evaluation_preserves_retrieval_order():
    embedding_provider = SentenceTransformerProvider(
        model_name="BAAI/bge-small-en-v1.5"
    )

    vector_store = InMemoryVectorStore()

    chunks = [
        DocumentChunk(
            chunk_id="security-1",
            document_id="doc-1",
            content=(
                "Employees must use multi-factor authentication "
                "to protect their company accounts."
            ),
            chunk_index=0,
        ),
        DocumentChunk(
            chunk_id="security-2",
            document_id="doc-1",
            content=(
                "Company systems require strong passwords and "
                "regular security verification."
            ),
            chunk_index=1,
        ),
        DocumentChunk(
            chunk_id="finance-1",
            document_id="doc-1",
            content=(
                "The finance department prepares monthly revenue "
                "and expense reports."
            ),
            chunk_index=2,
        ),
    ]

    indexer = VectorIndexer(
        embedding_provider=embedding_provider,
        vector_store=vector_store,
    )

    indexer.index_chunks(chunks)

    retrieval_engine = DenseRetrievalEngine(
        embedding_provider=embedding_provider,
        vector_store=vector_store,
    )

    evaluator = RAGRetrievalEvaluator(
        retrieval_engine=retrieval_engine,
    )

    case = RAGEvaluationCase(
        case_id="security-002",
        question=(
            "What security measures protect company accounts?"
        ),
        expected_answer=(
            "Multi-factor authentication and strong passwords."
        ),
        relevant_chunks=[
            "security-1",
            "security-2",
        ],
    )

    result = evaluator.evaluate_case(
        case,
        k=3,
    )

    direct_result = retrieval_engine.retrieve(
        case.question,
        RetrievalConfig(top_k=3),
    )

    direct_ids = [
        chunk.chunk_id
        for chunk in direct_result.chunks
    ]

    assert result.retrieved_chunks == direct_ids

def test_real_hybrid_retrieval_evaluation():
    embedding_provider = SentenceTransformerProvider(
        model_name="BAAI/bge-small-en-v1.5"
    )

    vector_store = InMemoryVectorStore()

    chunks = [
        DocumentChunk(
            chunk_id="security-1",
            document_id="doc-1",
            content=(
                "Employees must use multi-factor authentication "
                "to protect their company accounts."
            ),
            chunk_index=0,
        ),
        DocumentChunk(
            chunk_id="security-2",
            document_id="doc-1",
            content=(
                "Company systems require strong passwords and "
                "regular security verification."
            ),
            chunk_index=1,
        ),
        DocumentChunk(
            chunk_id="finance-1",
            document_id="doc-1",
            content=(
                "The finance department prepares monthly revenue "
                "and expense reports."
            ),
            chunk_index=2,
        ),
        DocumentChunk(
            chunk_id="hr-1",
            document_id="doc-1",
            content=(
                "Employees can request vacation leave through "
                "the human resources portal."
            ),
            chunk_index=3,
        ),
    ]

    indexer = VectorIndexer(
        embedding_provider=embedding_provider,
        vector_store=vector_store,
    )

    indexed_count = indexer.index_chunks(chunks)

    assert indexed_count == 4

    dense_engine = DenseRetrievalEngine(
        embedding_provider=embedding_provider,
        vector_store=vector_store,
    )

    bm25_engine = BM25RetrievalEngine(chunks)

    hybrid_engine = HybridRetrievalEngine(
        dense_engine=dense_engine,
        bm25_engine=bm25_engine,
    )

    evaluator = RAGRetrievalEvaluator(
        retrieval_engine=hybrid_engine,
    )

    case = RAGEvaluationCase(
        case_id="security-hybrid-001",
        question=(
            "How does the company protect employee accounts?"
        ),
        expected_answer=(
            "The company protects employee accounts using "
            "multi-factor authentication and strong passwords."
        ),
        relevant_chunks=[
            "security-1",
            "security-2",
        ],
    )

    result = evaluator.evaluate_case(
        case,
        k=3,
    )

    assert result.case_id == "security-hybrid-001"

    assert result.retrieved_chunks

    assert result.metrics.k == 3

    assert 0.0 <= result.metrics.recall_at_k <= 1.0
    assert 0.0 <= result.metrics.precision_at_k <= 1.0
    assert 0.0 <= result.metrics.reciprocal_rank <= 1.0

    assert "security-1" in result.retrieved_chunks

    assert result.metrics.recall_at_k > 0.0
    assert result.metrics.reciprocal_rank > 0.0

def test_dense_and_hybrid_can_be_evaluated_on_same_case():
    embedding_provider = SentenceTransformerProvider(
        model_name="BAAI/bge-small-en-v1.5"
    )

    vector_store = InMemoryVectorStore()

    chunks = [
        DocumentChunk(
            chunk_id="python-1",
            document_id="doc-1",
            content=(
                "Python is widely used for machine learning "
                "and artificial intelligence applications."
            ),
            chunk_index=0,
        ),
        DocumentChunk(
            chunk_id="python-2",
            document_id="doc-1",
            content=(
                "Python provides libraries such as NumPy and "
                "Pandas for data processing."
            ),
            chunk_index=1,
        ),
        DocumentChunk(
            chunk_id="finance-1",
            document_id="doc-1",
            content=(
                "The finance department prepares quarterly "
                "financial reports."
            ),
            chunk_index=2,
        ),
        DocumentChunk(
            chunk_id="hr-1",
            document_id="doc-1",
            content=(
                "Employees submit leave requests through "
                "the human resources system."
            ),
            chunk_index=3,
        ),
    ]

    indexer = VectorIndexer(
        embedding_provider=embedding_provider,
        vector_store=vector_store,
    )

    indexer.index_chunks(chunks)

    dense_engine = DenseRetrievalEngine(
        embedding_provider=embedding_provider,
        vector_store=vector_store,
    )

    bm25_engine = BM25RetrievalEngine(chunks)

    hybrid_engine = HybridRetrievalEngine(
        dense_engine=dense_engine,
        bm25_engine=bm25_engine,
    )

    case = RAGEvaluationCase(
        case_id="python-001",
        question=(
            "Which programming language is commonly used "
            "for machine learning?"
        ),
        expected_answer="Python.",
        relevant_chunks=[
            "python-1",
        ],
    )

    dense_result = RAGRetrievalEvaluator(
        retrieval_engine=dense_engine,
    ).evaluate_case(
        case,
        k=3,
    )

    hybrid_result = RAGRetrievalEvaluator(
        retrieval_engine=hybrid_engine,
    ).evaluate_case(
        case,
        k=3,
    )

    assert dense_result.case_id == case.case_id
    assert hybrid_result.case_id == case.case_id

    assert dense_result.metrics.k == 3
    assert hybrid_result.metrics.k == 3

    assert dense_result.retrieved_chunks
    assert hybrid_result.retrieved_chunks

    assert dense_result.metrics.recall_at_k >= 0.0
    assert hybrid_result.metrics.recall_at_k >= 0.0