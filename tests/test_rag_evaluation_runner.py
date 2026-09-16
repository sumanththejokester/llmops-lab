from unittest.mock import MagicMock

import pytest

from app.rag.models import DocumentChunk
from app.rag.retrieval.models import RetrievalResult
from app.rag_evaluation.models import (
    RAGEvaluationCase,
    RAGEvaluationDataset,
)
from app.rag_evaluation.runner import (
    RAGEvaluationRunner,
)


def make_dataset():
    return RAGEvaluationDataset(
        dataset_id="dataset-001",
        name="Security Evaluation",
        cases=[
            RAGEvaluationCase(
                case_id="case-001",
                question="How are accounts protected?",
                expected_answer=(
                    "Accounts are protected using MFA."
                ),
                relevant_chunks=["chunk-1"],
            ),
            RAGEvaluationCase(
                case_id="case-002",
                question="What is required for login?",
                expected_answer=(
                    "Strong authentication is required."
                ),
                relevant_chunks=["chunk-2"],
            ),
        ],
    )


def make_chunk(chunk_id):
    return DocumentChunk(
        chunk_id=chunk_id,
        document_id="doc-1",
        content=f"Content for {chunk_id}.",
        chunk_index=0,
    )


def make_engine():
    engine = MagicMock()

    def retrieve(query, config):
        if "protected" in query:
            chunk_id = "chunk-1"
        else:
            chunk_id = "chunk-2"

        return RetrievalResult(
            query=query,
            chunks=[
                make_chunk(chunk_id),
            ],
            scores=[0.95],
        )

    engine.retrieve.side_effect = retrieve

    return engine


def test_runner_evaluates_entire_dataset():
    dataset = make_dataset()
    engine = make_engine()

    runner = RAGEvaluationRunner(
        retrieval_engine=engine,
    )

    result = runner.run(
        dataset=dataset,
        retrieval_strategy="dense",
        k=5,
    )

    assert result.dataset_id == "dataset-001"
    assert result.retrieval_strategy == "dense"
    assert result.k == 5

    assert result.total_cases == 2
    assert result.evaluated_cases == 2
    assert result.failed_cases == 0

    assert len(result.results) == 2
    assert result.failures == []


def test_runner_records_case_results():
    dataset = make_dataset()
    engine = make_engine()

    runner = RAGEvaluationRunner(
        retrieval_engine=engine,
    )

    result = runner.run(
        dataset=dataset,
        retrieval_strategy="dense",
        k=5,
    )

    assert result.results[0].case_id == "case-001"
    assert result.results[1].case_id == "case-002"

    assert result.results[0].metrics.recall_at_k == 1.0
    assert result.results[1].metrics.recall_at_k == 1.0


def test_runner_continues_after_case_failure():
    dataset = make_dataset()

    engine = MagicMock()

    engine.retrieve.side_effect = [
        RuntimeError("Retrieval failed."),
        RetrievalResult(
            query="What is required for login?",
            chunks=[
                make_chunk("chunk-2"),
            ],
            scores=[0.95],
        ),
    ]

    runner = RAGEvaluationRunner(
        retrieval_engine=engine,
    )

    result = runner.run(
        dataset=dataset,
        retrieval_strategy="dense",
        k=5,
    )

    assert result.total_cases == 2
    assert result.evaluated_cases == 1
    assert result.failed_cases == 1

    assert len(result.results) == 1
    assert len(result.failures) == 1

    assert result.failures[0]["case_id"] == "case-001"
    assert "Retrieval failed." in result.failures[0]["error"]

    assert result.results[0].case_id == "case-002"


def test_runner_rejects_invalid_dataset():
    engine = MagicMock()

    runner = RAGEvaluationRunner(
        retrieval_engine=engine,
    )

    with pytest.raises(TypeError):
        runner.run(
            dataset="not-a-dataset",
            retrieval_strategy="dense",
        )


def test_runner_rejects_empty_strategy():
    engine = MagicMock()

    runner = RAGEvaluationRunner(
        retrieval_engine=engine,
    )

    with pytest.raises(ValueError):
        runner.run(
            dataset=make_dataset(),
            retrieval_strategy="",
        )


def test_runner_rejects_invalid_k():
    engine = MagicMock()

    runner = RAGEvaluationRunner(
        retrieval_engine=engine,
    )

    with pytest.raises(ValueError):
        runner.run(
            dataset=make_dataset(),
            retrieval_strategy="dense",
            k=0,
        )


def test_runner_rejects_missing_engine():
    with pytest.raises(ValueError):
        RAGEvaluationRunner(
            retrieval_engine=None,
        )