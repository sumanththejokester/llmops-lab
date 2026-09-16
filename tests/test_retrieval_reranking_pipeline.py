from unittest.mock import MagicMock

from app.rag.models import DocumentChunk
from app.rag.retrieval.models import RetrievalConfig, RetrievalResult
from app.rag.retrieval.pipeline import RetrievalRerankingPipeline
from app.rag.reranking.models import (
    RerankedChunk,
    RerankingConfig,
    RerankingResult,
)


def create_chunk() -> DocumentChunk:
    return DocumentChunk(
        chunk_id="chunk-1",
        document_id="doc-1",
        content="Python is used for machine learning.",
        chunk_index=0,
    )


def test_pipeline_runs_retrieval_then_reranking():
    retrieval_engine = MagicMock()

    retrieval_result = RetrievalResult(
        query="How is Python used?",
        chunks=[create_chunk()],
        scores=[0.8],
    )

    retrieval_engine.retrieve.return_value = retrieval_result

    reranker = MagicMock()

    reranking_result = RerankingResult(
        query="How is Python used?",
        chunks=[
            RerankedChunk(
                chunk=create_chunk(),
                score=0.95,
                rank=1,
            )
        ],
    )

    reranker.rerank.return_value = reranking_result

    pipeline = RetrievalRerankingPipeline(
        retrieval_engine=retrieval_engine,
        reranker=reranker,
    )

    result = pipeline.run(
        "How is Python used?",
        RetrievalConfig(top_k=5),
        RerankingConfig(top_k=1),
    )

    assert result.count == 1
    assert result.chunks[0].score == 0.95

    retrieval_engine.retrieve.assert_called_once_with(
        "How is Python used?",
        RetrievalConfig(top_k=5),
    )

    reranker.rerank.assert_called_once_with(
        "How is Python used?",
        retrieval_result,
        RerankingConfig(top_k=1),
    )


def test_pipeline_passes_default_configs():
    retrieval_engine = MagicMock()

    retrieval_result = RetrievalResult(
        query="test",
        chunks=[],
        scores=[],
    )

    retrieval_engine.retrieve.return_value = retrieval_result

    reranker = MagicMock()

    reranker.rerank.return_value = RerankingResult(
        query="test",
        chunks=[],
    )

    pipeline = RetrievalRerankingPipeline(
        retrieval_engine=retrieval_engine,
        reranker=reranker,
    )

    pipeline.run("test")

    retrieval_engine.retrieve.assert_called_once_with(
        "test",
        None,
    )

    reranker.rerank.assert_called_once_with(
        "test",
        retrieval_result,
        None,
    )


def test_pipeline_returns_reranker_result():
    retrieval_engine = MagicMock()

    retrieval_result = RetrievalResult(
        query="test",
        chunks=[create_chunk()],
        scores=[0.7],
    )

    retrieval_engine.retrieve.return_value = retrieval_result

    reranker = MagicMock()

    expected = RerankingResult(
        query="test",
        chunks=[
            RerankedChunk(
                chunk=create_chunk(),
                score=0.91,
                rank=1,
            )
        ],
    )

    reranker.rerank.return_value = expected

    pipeline = RetrievalRerankingPipeline(
        retrieval_engine=retrieval_engine,
        reranker=reranker,
    )

    result = pipeline.run("test")

    assert result is expected