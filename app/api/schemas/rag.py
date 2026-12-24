from typing import Any

from pydantic import Field

from app.api.schemas.common import ApiModel, ExecutionMetadata


class RAGConversationCreate(ApiModel):
    title: str = Field(default="New RAG Chat", min_length=1, max_length=80)
    provider: str = "ollama"
    model: str = "qwen3:4b"


class RAGConversationResponse(ApiModel):
    conversation_id: str
    title: str
    document_id: str | None
    document_filename: str | None
    provider: str
    model: str
    messages: list[dict[str, Any]]


class RAGMessageRequest(ApiModel):
    query: str = Field(min_length=1, max_length=20000)


class RAGMessageResponse(ApiModel):
    answer: str
    citations: list[dict[str, Any]]
    metadata: dict[str, Any]
    execution: ExecutionMetadata
