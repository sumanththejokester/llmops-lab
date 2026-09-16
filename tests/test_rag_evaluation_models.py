from datetime import datetime, timezone

import pytest

from app.rag_evaluation.models import (
    RAGEvaluationCase,
    RAGEvaluationDataset,
)


def make_case() -> RAGEvaluationCase:
    return RAGEvaluationCase(
        case_id="case-001",
        question="What is the project deadline?",
        expected_answer="The project deadline is December 31.",
        relevant_sources=["project.pdf"],
        relevant_chunks=["chunk-1", "chunk-2"],
        metadata={"category": "project"},
    )


def test_evaluation_case_creation():
    case = make_case()

    assert case.case_id == "case-001"
    assert case.question == "What is the project deadline?"
    assert case.expected_answer == "The project deadline is December 31."
    assert case.relevant_sources == ["project.pdf"]
    assert case.relevant_chunks == ["chunk-1", "chunk-2"]


def test_evaluation_case_to_dict_and_from_dict():
    case = make_case()

    restored = RAGEvaluationCase.from_dict(case.to_dict())

    assert restored == case


def test_evaluation_case_rejects_empty_question():
    with pytest.raises(ValueError):
        RAGEvaluationCase(
            case_id="case-001",
            question="",
            expected_answer="Some answer",
        )


def test_evaluation_case_rejects_empty_expected_answer():
    with pytest.raises(ValueError):
        RAGEvaluationCase(
            case_id="case-001",
            question="Some question",
            expected_answer="",
        )


def test_dataset_creation():
    case = make_case()

    dataset = RAGEvaluationDataset(
        dataset_id="rag-eval-v1",
        name="RAG Evaluation Dataset",
        cases=[case],
    )

    assert dataset.dataset_id == "rag-eval-v1"
    assert dataset.name == "RAG Evaluation Dataset"
    assert dataset.size == 1
    assert dataset.get_case("case-001") == case


def test_dataset_add_case():
    dataset = RAGEvaluationDataset(
        dataset_id="rag-eval-v1",
        name="RAG Evaluation Dataset",
    )

    dataset.add_case(make_case())

    assert dataset.size == 1
    assert dataset.get_case("case-001") is not None


def test_dataset_rejects_duplicate_case():
    dataset = RAGEvaluationDataset(
        dataset_id="rag-eval-v1",
        name="RAG Evaluation Dataset",
        cases=[make_case()],
    )

    with pytest.raises(ValueError):
        dataset.add_case(make_case())


def test_dataset_to_dict_and_from_dict():
    dataset = RAGEvaluationDataset(
        dataset_id="rag-eval-v1",
        name="RAG Evaluation Dataset",
        version="1.0",
        cases=[make_case()],
        metadata={"source": "manual"},
        created_at=datetime.now(timezone.utc),
    )

    restored = RAGEvaluationDataset.from_dict(
        dataset.to_dict()
    )

    assert restored.dataset_id == dataset.dataset_id
    assert restored.name == dataset.name
    assert restored.version == dataset.version
    assert restored.cases == dataset.cases
    assert restored.metadata == dataset.metadata