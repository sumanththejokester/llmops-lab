from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class ToolCall:
    tool_name: str
    arguments: dict[str, Any] = field(
        default_factory=dict
    )
    call_id: str | None = None

    def __post_init__(self):
        if not self.tool_name.strip():
            raise ValueError(
                "tool_name must not be empty."
            )


@dataclass
class AgentStep:
    step_number: int
    input_text: str | None = None
    model_output: str | None = None
    tool_call: ToolCall | None = None
    tool_output: Any = None
    error: str | None = None
    started_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    ended_at: datetime | None = None
    metadata: dict[str, Any] = field(
        default_factory=dict
    )

    @property
    def completed(self) -> bool:
        return self.ended_at is not None

    @property
    def duration_ms(self) -> float | None:
        if self.ended_at is None:
            return None

        return (
            self.ended_at - self.started_at
        ).total_seconds() * 1000


@dataclass
class AgentState:
    input_text: str
    messages: list[dict[str, Any]] = field(
        default_factory=list
    )
    steps: list[AgentStep] = field(
        default_factory=list
    )
    finished: bool = False
    final_output: str | None = None
    error: str | None = None
    metadata: dict[str, Any] = field(
        default_factory=dict
    )

    @property
    def step_count(self) -> int:
        return len(self.steps)

    def add_step(self, step: AgentStep) -> None:
        self.steps.append(step)


@dataclass
class AgentResult:
    input_text: str
    output: str | None
    success: bool
    model: str | None = None
    provider: str | None = None
    run_id: str | None = None
    trace_id: str | None = None
    steps: list[AgentStep] = field(
        default_factory=list
    )
    error: str | None = None
    metadata: dict[str, Any] = field(
        default_factory=dict
    )

    @property
    def step_count(self) -> int:
        return len(self.steps)

    @property
    def tool_call_count(self) -> int:
        return sum(
            1
            for step in self.steps
            if step.tool_call is not None
        )
