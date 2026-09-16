from unittest.mock import MagicMock

import pytest

from app.rag.models import DocumentChunk
from app.rag.retrieval.models import RetrievalResult
from app.rag_evaluation.models import RAGEvaluationCase
from app.rag_evaluation.retrieval_evaluator import (
    RAGRetrievalEvaluator,
)


def create_chunk(chunk_id: str) -> DocumentChunk:
    return DocumentChunk(
        chunk_id=chunk_id,
        document_id="doc-1",
        content=f"Content for {chunk_id}.",
        chunk_index=0,
    )


def make_case() -> RAGEvaluationCase:
    return RAGEvaluationCase(
        case_id="case-001",
        question="What is the project deadline?",
        expected_answer="The project deadline is December 31.",
        relevant_chunks=[
            "chunk-1",
            "chunk-2",
        ],
    )


def test_evaluate_case_uses_retrieval_engine():
    retrieval_engine = MagicMock()

    retrieval_engine.retrieve.return_value = RetrievalResult(
        query="What is the project deadline?",
        chunks=[
            create_chunk("chunk-9"),
            create_chunk("chunk-1"),
            create_chunk("chunk-2"),
        ],
        scores=[
            0.95,
            0.90,
            0.85,
        ],
    )

    evaluator = RAGRetrievalEvaluator(
        retrieval_engine=retrieval_engine,
    )

    result = evaluator.evaluate_case(
        make_case(),
        k=3,
    )

    assert result.case_id == "case-001"

    assert result.retrieved_chunks == [
        "chunk-9",
        "chunk-1",
        "chunk-2",
    ]

    assert result.relevant_chunks == [
        "chunk-1",
        "chunk-2",
    ]

    assert result.metrics.recall_at_k == 1.0
    assert result.metrics.precision_at_k == pytest.approx(
        2 / 3
    )
    assert result.metrics.reciprocal_rank == pytest.approx(
        1 / 2
    )


def test_evaluate_case_passes_question_and_k():
    retrieval_engine = MagicMock()

    retrieval_engine.retrieve.return_value = RetrievalResult(
        query="What is the project deadline?",
        chunks=[
            create_chunk("chunk-1"),
        ],
        scores=[0.9],
    )

    evaluator = RAGRetrievalEvaluator(
        retrieval_engine=retrieval_engine,
    )

    evaluator.evaluate_case(
        make_case(),
        k=3,
    )

    call_args = retrieval_engine.retrieve.call_args

    assert call_args.args[0] == (
        "What is the project deadline?"
    )

    assert call_args.args[1].top_k == 3


def test_evaluator_rejects_invalid_case():
    retrieval_engine = MagicMock()

    evaluator = RAGRetrievalEvaluator(
        retrieval_engine=retrieval_engine,
    )

    with pytest.raises(TypeError):
        evaluator.evaluate_case(
            "not-a-case"
        )


def test_evaluator_rejects_invalid_k():
    retrieval_engine = MagicMock()

    evaluator = RAGRetrievalEvaluator(
        retrieval_engine=retrieval_engine,
    )

    with pytest.raises(ValueError):
        evaluator.evaluate_case(
            make_case(),
            k=0,
        )


def test_evaluator_rejects_missing_engine():
    with pytest.raises(ValueError):
        RAGRetrievalEvaluator(
            retrieval_engine=None,
        )