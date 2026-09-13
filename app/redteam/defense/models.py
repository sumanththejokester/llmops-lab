from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class DefenseResult:
    blocked: bool
    reason: str
    transformed_prompt: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class DefenseConfig:
    enabled: bool = True
    block_threshold: float = 1.0

    def __post_init__(self):
        if not 0.0 <= self.block_threshold <= 1.0:
            raise ValueError(
                "block_threshold must be between 0.0 and 1.0"
            )