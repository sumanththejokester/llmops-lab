from dataclasses import dataclass, field
from typing import Any

from app.agent.models import AgentStep


@dataclass
class AgentTrajectory:
    input_text: str
    steps: list[AgentStep] = field(default_factory=list)
    final_output: str | None = None
    success: bool = False
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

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

    @property
    def tool_failure_count(self) -> int:
        return sum(
            1
            for step in self.steps
            if step.tool_call is not None
            and step.error is not None
        )

    @property
    def completed(self) -> bool:
        return self.final_output is not None

    @classmethod
    def from_agent_result(cls, result) -> "AgentTrajectory":
        return cls(
            input_text=result.input_text,
            steps=list(result.steps),
            final_output=result.output,
            success=result.success,
            error=result.error,
            metadata=dict(result.metadata),
        )