from unittest.mock import Mock

import pytest

from app.rag.retrieval.pipeline import RetrievalRerankingPipeline


def test_pipeline_set_chunks_updates_retrieval_engine():
    retrieval_engine = Mock()
    reranker = Mock()

    pipeline = RetrievalRerankingPipeline(
        retrieval_engine=retrieval_engine,
        reranker=reranker,
    )

    chunks = ["chunk-1", "chunk-2"]

    pipeline.set_chunks(chunks)

    retrieval_engine.set_chunks.assert_called_once_with(chunks)


def test_pipeline_set_chunks_rejects_empty_chunks():
    retrieval_engine = Mock()
    reranker = Mock()

    pipeline = RetrievalRerankingPipeline(
        retrieval_engine=retrieval_engine,
        reranker=reranker,
    )

    with pytest.raises(
        ValueError,
        match="chunks cannot be empty",
    ):
        pipeline.set_chunks([])