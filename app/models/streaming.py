from dataclasses import dataclass, field
from typing import Any, Literal


StreamEventType = Literal[
    "started", "text_delta", "reasoning_delta", "usage", "completed", "error"
]


@dataclass(frozen=True)
class GenerationStreamEvent:
    """Provider-neutral incremental generation event."""

    type: StreamEventType
    text: str | None = None
    reasoning: str | None = None
    finish_reason: str | None = None
    usage: dict[str, int | None] | None = None
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": self.type,
            "text": self.text,
            "reasoning": self.reasoning,
            "finish_reason": self.finish_reason,
            "usage": self.usage,
            "error": self.error,
            "metadata": self.metadata,
        }
