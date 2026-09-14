from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ExpectedToolCall:
    tool_name: str
    arguments: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ExpectedTrajectory:
    expected_output: str | None = None
    expected_tools: list[ExpectedToolCall] = field(
        default_factory=list
    )
    max_steps: int | None = None
    metadata: dict[str, Any] = field(default_factory=dict)