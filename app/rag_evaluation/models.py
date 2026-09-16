from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class RAGEvaluationCase:
    """
    Ground-truth definition for one RAG evaluation example.

    A case contains the question, expected answer, and the evidence
    that should be retrieved from the source document.
    """

    case_id: str
    question: str
    expected_answer: str
    relevant_sources: list[str] = field(default_factory=list)
    relevant_chunks: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.case_id, str) or not self.case_id.strip():
            raise ValueError("case_id cannot be empty.")

        if not isinstance(self.question, str) or not self.question.strip():
            raise ValueError("question cannot be empty.")

        if (
            not isinstance(self.expected_answer, str)
            or not self.expected_answer.strip()
        ):
            raise ValueError("expected_answer cannot be empty.")

        if not isinstance(self.relevant_sources, list):
            raise TypeError("relevant_sources must be a list.")

        if not isinstance(self.relevant_chunks, list):
            raise TypeError("relevant_chunks must be a list.")

        if not isinstance(self.metadata, dict):
            raise TypeError("metadata must be a dictionary.")

    def to_dict(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "question": self.question,
            "expected_answer": self.expected_answer,
            "relevant_sources": list(self.relevant_sources),
            "relevant_chunks": list(self.relevant_chunks),
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RAGEvaluationCase":
        if not isinstance(data, dict):
            raise TypeError("data must be a dictionary.")

        return cls(
            case_id=data["case_id"],
            question=data["question"],
            expected_answer=data["expected_answer"],
            relevant_sources=list(data.get("relevant_sources", [])),
            relevant_chunks=list(data.get("relevant_chunks", [])),
            metadata=dict(data.get("metadata", {})),
        )


@dataclass
class RAGEvaluationDataset:
    """
    Collection of RAG evaluation cases.
    """

    dataset_id: str
    name: str
    cases: list[RAGEvaluationCase] = field(default_factory=list)
    version: str = "1.0"
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    def __post_init__(self) -> None:
        if not isinstance(self.dataset_id, str) or not self.dataset_id.strip():
            raise ValueError("dataset_id cannot be empty.")

        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("name cannot be empty.")

        if not isinstance(self.cases, list):
            raise TypeError("cases must be a list.")

        if not all(
            isinstance(case, RAGEvaluationCase)
            for case in self.cases
        ):
            raise TypeError(
                "cases must contain only RAGEvaluationCase objects."
            )

        if not isinstance(self.metadata, dict):
            raise TypeError("metadata must be a dictionary.")

    @property
    def size(self) -> int:
        return len(self.cases)

    def add_case(self, case: RAGEvaluationCase) -> None:
        if not isinstance(case, RAGEvaluationCase):
            raise TypeError("case must be a RAGEvaluationCase.")

        if any(
            existing.case_id == case.case_id
            for existing in self.cases
        ):
            raise ValueError(
                f"Evaluation case already exists: {case.case_id}"
            )

        self.cases.append(case)

    def get_case(self, case_id: str) -> RAGEvaluationCase | None:
        for case in self.cases:
            if case.case_id == case_id:
                return case

        return None

    def to_dict(self) -> dict[str, Any]:
        return {
            "dataset_id": self.dataset_id,
            "name": self.name,
            "version": self.version,
            "cases": [
                case.to_dict()
                for case in self.cases
            ],
            "metadata": dict(self.metadata),
            "created_at": self.created_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RAGEvaluationDataset":
        if not isinstance(data, dict):
            raise TypeError("data must be a dictionary.")

        created_at = data.get("created_at")

        if created_at:
            created_at_value = datetime.fromisoformat(created_at)
        else:
            created_at_value = datetime.now(timezone.utc)

        return cls(
            dataset_id=data["dataset_id"],
            name=data["name"],
            version=data.get("version", "1.0"),
            cases=[
                RAGEvaluationCase.from_dict(case)
                for case in data.get("cases", [])
            ],
            metadata=dict(data.get("metadata", {})),
            created_at=created_at_value,
        )