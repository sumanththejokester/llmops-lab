from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from app.core.config import settings

@dataclass
class RAGChatMessage:
    """A message in a document-scoped RAG conversation."""

    role: str
    content: str
    citations: list[dict[str, Any]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    def __post_init__(self) -> None:
        if self.role not in {"user", "assistant"}:
            raise ValueError("role must be 'user' or 'assistant'.")

        if not isinstance(self.content, str):
            raise TypeError("content must be a string.")

        if not self.content.strip():
            raise ValueError("content cannot be empty.")

        if not isinstance(self.citations, list):
            raise TypeError("citations must be a list.")

        if not isinstance(self.metadata, dict):
            raise TypeError("metadata must be a dictionary.")

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["created_at"] = self.created_at.isoformat()
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RAGChatMessage":
        created_at = data.get("created_at")

        if isinstance(created_at, str):
            created_at = datetime.fromisoformat(created_at)

        if created_at is None:
            created_at = datetime.now(timezone.utc)

        return cls(
            role=data["role"],
            content=data["content"],
            citations=data.get("citations", []),
            metadata=data.get("metadata", {}),
            created_at=created_at,
        )


@dataclass
class RAGChatConversation:
    """A persistent RAG conversation associated with one document."""

    conversation_id: str = field(default_factory=lambda: str(uuid4()))
    title: str = "New RAG Chat"

    document_id: str | None = None
    document_filename: str | None = None
    document_path: str | None = None

    provider: str = settings.default_provider
    model: str = settings.default_model

    messages: list[RAGChatMessage] = field(default_factory=list)

    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    updated_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    metadata: dict[str, Any] = field(default_factory=dict)

    def add_message(self, message: RAGChatMessage) -> None:
        if not isinstance(message, RAGChatMessage):
            raise TypeError("message must be an RAGChatMessage.")

        self.messages.append(message)
        self.updated_at = datetime.now(timezone.utc)

    def rename(self, title: str) -> None:
        title = title.strip()

        if not title:
            raise ValueError("title cannot be empty.")

        self.title = title
        self.updated_at = datetime.now(timezone.utc)

    def set_document(
        self,
        document_id: str,
        filename: str,
        path: str,
    ) -> None:
        if not document_id:
            raise ValueError("document_id cannot be empty.")

        if not filename:
            raise ValueError("filename cannot be empty.")

        if not path:
            raise ValueError("path cannot be empty.")

        self.document_id = document_id
        self.document_filename = filename
        self.document_path = path
        self.updated_at = datetime.now(timezone.utc)

    def to_dict(self) -> dict[str, Any]:
        return {
            "conversation_id": self.conversation_id,
            "title": self.title,
            "document_id": self.document_id,
            "document_filename": self.document_filename,
            "document_path": self.document_path,
            "provider": self.provider,
            "model": self.model,
            "messages": [
                message.to_dict()
                for message in self.messages
            ],
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
    ) -> "RAGChatConversation":
        created_at = data.get("created_at")
        updated_at = data.get("updated_at")

        if isinstance(created_at, str):
            created_at = datetime.fromisoformat(created_at)

        if isinstance(updated_at, str):
            updated_at = datetime.fromisoformat(updated_at)

        if created_at is None:
            created_at = datetime.now(timezone.utc)

        if updated_at is None:
            updated_at = created_at

        return cls(
            conversation_id=data["conversation_id"],
            title=data.get("title", "New RAG Chat"),
            document_id=data.get("document_id"),
            document_filename=data.get("document_filename"),
            document_path=data.get("document_path"),
            provider=data.get("provider", "ollama"),
            model=data.get("model", settings.default_model),
            messages=[
                RAGChatMessage.from_dict(message)
                for message in data.get("messages", [])
            ],
            created_at=created_at,
            updated_at=updated_at,
            metadata=data.get("metadata", {}),
        )
