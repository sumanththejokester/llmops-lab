from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class ChatMessage:
    role: str
    content: str
    timestamp: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if self.role not in {"system", "user", "assistant", "tool"}:
            raise ValueError(f"Unsupported message role: {self.role}")

        if not isinstance(self.content, str):
            raise TypeError("content must be a string.")


@dataclass
class ChatConversation:
    conversation_id: str
    messages: list[ChatMessage] = field(default_factory=list)
    model: str | None = None
    provider: str | None = None
    use_auto_routing: bool = False
    title: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def add_message(
        self,
        role: str,
        content: str,
        metadata: dict[str, Any] | None = None,
    ) -> ChatMessage:
        message = ChatMessage(
            role=role,
            content=content,
            metadata=metadata or {},
        )
        self.messages.append(message)
        return message

    @property
    def message_count(self) -> int:
        return len(self.messages)

    def history(self) -> list[dict[str, Any]]:
        return [
            {
                "role": message.role,
                "content": message.content,
            }
            for message in self.messages
        ]


@dataclass
class ChatResponse:
    conversation_id: str
    message: ChatMessage
    model: str
    provider: str
    run_id: str | None = None
    trace_id: str | None = None
    routing_reason: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
