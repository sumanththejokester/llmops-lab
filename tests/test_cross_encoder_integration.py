from app.rag.models import DocumentChunk
from app.rag.retrieval.models import RetrievalResult
from app.rag.reranking.cross_encoder import CrossEncoderReranker
from app.rag.reranking.models import RerankingConfig


def test_real_cross_encoder_reranking():
    reranker = CrossEncoderReranker(
        "cross-encoder/ms-marco-MiniLM-L-6-v2"
    )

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
            chunk_id="finance-1",
            document_id="doc-1",
            content=(
                "The finance department prepares monthly revenue "
                "and expense reports."
            ),
            chunk_index=1,
        ),
        DocumentChunk(
            chunk_id="security-2",
            document_id="doc-1",
            content=(
                "Company systems require strong passwords and "
                "regular security verification."
            ),
            chunk_index=2,
        ),
    ]

    retrieval_result = RetrievalResult(
        query="How does the company protect employee accounts?",
        chunks=chunks,
        scores=[0.80, 0.60, 0.70],
    )

    result = reranker.rerank(
        retrieval_result.query,
        retrieval_result,
        RerankingConfig(top_k=2),
    )

    assert result.count == 2

    retrieved_ids = [
        item.chunk.chunk_id
        for item in result.chunks
    ]

    assert "security-1" in retrieved_ids
    assert "finance-1" not in retrieved_ids

    assert result.chunks[0].rank == 1
    assert result.chunks[1].rank == 2

    assert result.chunks[0].score >= result.chunks[1].score

    assert (
        result.metadata["reranker"]
        == "cross-encoder/ms-marco-MiniLM-L-6-v2"
    )

    assert result.metadata["candidate_count"] == 3
    assert result.metadata["returned_count"] == 2