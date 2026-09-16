from app.rag.embeddings.sentence_transformer import SentenceTransformerProvider
from app.rag.models import DocumentChunk
from app.rag.vectorstore.in_memory import InMemoryVectorStore
from app.rag.vectorstore.indexer import VectorIndexer


def test_real_bge_semantic_search() -> None:
    embedding_provider = SentenceTransformerProvider(
        model_name="BAAI/bge-small-en-v1.5"
    )

    vector_store = InMemoryVectorStore()

    indexer = VectorIndexer(
        embedding_provider=embedding_provider,
        vector_store=vector_store,
    )

    chunks = [
        DocumentChunk(
            chunk_id="security-1",
            document_id="doc-1",
            content=(
                "Employees must use multi-factor authentication "
                "when accessing company systems."
            ),
            chunk_index=0,
        ),
        DocumentChunk(
            chunk_id="security-2",
            document_id="doc-1",
            content=(
                "Security audits are performed every quarter "
                "to identify vulnerabilities."
            ),
            chunk_index=1,
        ),
        DocumentChunk(
            chunk_id="finance-1",
            document_id="doc-1",
            content=(
                "The finance department prepares monthly "
                "revenue and expense reports."
            ),
            chunk_index=2,
        ),
        DocumentChunk(
            chunk_id="hr-1",
            document_id="doc-1",
            content=(
                "Employees receive twenty days of annual "
                "paid vacation."
            ),
            chunk_index=3,
        ),
    ]

    indexed_count = indexer.index_chunks(chunks)

    assert indexed_count == 4
    assert vector_store.count() == 4

    query = (
        "How does the company protect employee accounts "
        "and systems?"
    )

    query_embedding = embedding_provider.embed(query)

    results = vector_store.search(
        query_embedding=query_embedding,
        top_k=4,
    )

    assert len(results) == 4

    returned_ids = [
        result.record.record_id
        for result in results
    ]

    # The authentication chunk should be highly relevant.
    assert returned_ids[0] == "security-1"

    # Results must be sorted by descending similarity.
    scores = [
        result.score
        for result in results
    ]

    assert scores == sorted(
        scores,
        reverse=True,
    )

    # Finance should not be the top result for this query.
    assert returned_ids[0] != "finance-1"

    # Ranking metadata should be consistent.
    assert [
        result.rank
        for result in results
    ] == [1, 2, 3, 4]