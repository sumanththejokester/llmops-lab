from datetime import datetime
from typing import Any

from pydantic import Field

from app.api.schemas.common import ApiModel, ExecutionMetadata, GenerationOptions


class ChatMessageResponse(ApiModel):
    role: str
    content: str
    timestamp: datetime
    metadata: dict[str, Any]


class ConversationCreate(ApiModel):
    model: str | None = None
    provider: str | None = None
    use_auto_routing: bool = False
    title: str | None = Field(default=None, max_length=40)


class ConversationUpdate(ApiModel):
    title: str = Field(min_length=1, max_length=40)


class ConversationResponse(ApiModel):
    conversation_id: str
    title: str | None
    model: str | None
    provider: str | None
    use_auto_routing: bool
    messages: list[ChatMessageResponse]
    message_count: int


class MessageCreate(ApiModel):
    content: str = Field(min_length=1, max_length=20000)
    model: str | None = None
    provider: str | None = None
    use_auto_routing: bool | None = None
    use_agent: bool = False
    options: GenerationOptions = Field(default_factory=GenerationOptions)


class MessageResponse(ApiModel):
    conversation_id: str
    message: ChatMessageResponse
    execution: ExecutionMetadata
    routing_reason: str | None = None
    metadata: dict[str, Any]
