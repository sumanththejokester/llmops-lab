from app.rag.embeddings.sentence_transformer import SentenceTransformerProvider
from app.rag.models import DocumentChunk
from app.rag.retrieval.dense import DenseRetrievalEngine
from app.rag.retrieval.models import RetrievalConfig
from app.rag.vectorstore.in_memory import InMemoryVectorStore
from app.rag.vectorstore.indexer import VectorIndexer


def test_real_bge_dense_retrieval():
    embedding_provider = SentenceTransformerProvider(
        "BAAI/bge-small-en-v1.5"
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
    assert vector_store.count() == 4

    retrieval_engine = DenseRetrievalEngine(
        embedding_provider=embedding_provider,
        vector_store=vector_store,
    )

    result = retrieval_engine.retrieve(
        "How does the company protect employee accounts?",
        RetrievalConfig(top_k=3),
    )

    assert result.count == 3
    assert result.scores == sorted(result.scores, reverse=True)

    retrieved_ids = [chunk.chunk_id for chunk in result.chunks]

    assert "security-1" in retrieved_ids
    assert retrieved_ids[0] == "security-1"
    assert "finance-1" not in retrieved_ids[:2]