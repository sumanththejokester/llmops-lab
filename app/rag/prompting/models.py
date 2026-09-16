from dataclasses import dataclass, field
from typing import Any


@dataclass
class PromptConfig:
    system_instruction: str = (
        "You are a helpful assistant. "
        "Answer the user's question using the provided context. "
        "If the answer cannot be found in the context, "
        "say that you do not have enough information."
    )
    include_sources: bool = True

    def __post_init__(self) -> None:
        if not self.system_instruction.strip():
            raise ValueError("system_instruction cannot be empty.")


@dataclass
class PromptResult:
    system_prompt: str
    user_prompt: str
    full_prompt: str
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def total_characters(self) -> int:
        return len(self.full_prompt)