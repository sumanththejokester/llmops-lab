from unittest.mock import MagicMock, patch

from app.rag.models import DocumentChunk
from app.rag.retrieval.models import RetrievalResult
from app.rag.reranking.cross_encoder import CrossEncoderReranker
from app.rag.reranking.models import RerankingConfig


def create_retrieval_result() -> RetrievalResult:
    chunks = [
        DocumentChunk(
            chunk_id="chunk-1",
            document_id="doc-1",
            content="Python is used for machine learning.",
            chunk_index=0,
        ),
        DocumentChunk(
            chunk_id="chunk-2",
            document_id="doc-1",
            content="The finance team prepares revenue reports.",
            chunk_index=1,
        ),
        DocumentChunk(
            chunk_id="chunk-3",
            document_id="doc-1",
            content="Python provides libraries for AI.",
            chunk_index=2,
        ),
    ]

    return RetrievalResult(
        query="How is Python used for AI?",
        chunks=chunks,
        scores=[0.8, 0.5, 0.7],
    )


@patch(
    "app.rag.reranking.cross_encoder.CrossEncoder"
)
def test_cross_encoder_reranks_candidates(mock_cross_encoder):
    mock_model = MagicMock()

    mock_model.predict.return_value = [
        0.4,
        0.1,
        0.9,
    ]

    mock_cross_encoder.return_value = mock_model

    reranker = CrossEncoderReranker(
        "test-reranker"
    )

    result = reranker.rerank(
        "How is Python used for AI?",
        create_retrieval_result(),
        RerankingConfig(top_k=2),
    )

    assert result.count == 2

    assert result.chunks[0].chunk.chunk_id == "chunk-3"
    assert result.chunks[1].chunk.chunk_id == "chunk-1"

    assert result.chunks[0].score == 0.9
    assert result.chunks[0].rank == 1


@patch(
    "app.rag.reranking.cross_encoder.CrossEncoder"
)
def test_cross_encoder_receives_query_chunk_pairs(
    mock_cross_encoder,
):
    mock_model = MagicMock()

    mock_model.predict.return_value = [
        0.5,
        0.4,
        0.3,
    ]

    mock_cross_encoder.return_value = mock_model

    reranker = CrossEncoderReranker(
        "test-reranker"
    )

    retrieval_result = create_retrieval_result()

    reranker.rerank(
        "How is Python used for AI?",
        retrieval_result,
    )

    mock_model.predict.assert_called_once_with(
        [
            [
                "How is Python used for AI?",
                "Python is used for machine learning.",
            ],
            [
                "How is Python used for AI?",
                "The finance team prepares revenue reports.",
            ],
            [
                "How is Python used for AI?",
                "Python provides libraries for AI.",
            ],
        ]
    )


@patch(
    "app.rag.reranking.cross_encoder.CrossEncoder"
)
def test_cross_encoder_respects_threshold(
    mock_cross_encoder,
):
    mock_model = MagicMock()

    mock_model.predict.return_value = [
        0.9,
        0.4,
        0.7,
    ]

    mock_cross_encoder.return_value = mock_model

    reranker = CrossEncoderReranker(
        "test-reranker"
    )

    result = reranker.rerank(
        "How is Python used for AI?",
        create_retrieval_result(),
        RerankingConfig(
            top_k=3,
            score_threshold=0.6,
        ),
    )

    assert result.count == 2
    assert all(
        chunk.score >= 0.6
        for chunk in result.chunks
    )


@patch(
    "app.rag.reranking.cross_encoder.CrossEncoder"
)
def test_cross_encoder_empty_candidates(
    mock_cross_encoder,
):
    mock_cross_encoder.return_value = MagicMock()

    reranker = CrossEncoderReranker(
        "test-reranker"
    )

    empty_result = RetrievalResult(
        query="test",
        chunks=[],
        scores=[],
    )

    result = reranker.rerank(
        "test",
        empty_result,
    )

    assert result.count == 0
    assert result.metadata["candidate_count"] == 0


@patch(
    "app.rag.reranking.cross_encoder.CrossEncoder"
)
def test_cross_encoder_metadata(mock_cross_encoder):
    mock_cross_encoder.return_value = MagicMock(
        predict=MagicMock(
            return_value=[0.9, 0.8, 0.7]
        )
    )

    reranker = CrossEncoderReranker(
        "test-reranker"
    )

    result = reranker.rerank(
        "How is Python used?",
        create_retrieval_result(),
        RerankingConfig(top_k=2),
    )

    assert result.metadata["reranker"] == "test-reranker"
    assert result.metadata["candidate_count"] == 3
    assert result.metadata["returned_count"] == 2
    assert result.metadata["top_k"] == 2