from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class PromptVariant:
    name: str
    template: str
    metadata: dict[str, Any] = field(
        default_factory=dict
    )

    def render(self, input_text: str) -> str:
        return self.template.format(
            input=input_text
        )


@dataclass
class PromptCaseResult:
    case_id: str
    prompt_variant: str
    output: str
    evaluation_score: float
    passed: bool

    latency_ms: float | None = None
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    tokens_per_second: float | None = None

    evaluation_id: str | None = None
    run_id: str | None = None
    trace_id: str | None = None

    metadata: dict[str, Any] = field(
        default_factory=dict
    )


@dataclass
class PromptExperimentResult:
    experiment_id: str
    model: str
    provider: str
    prompt_variants: list[str]
    results: list[PromptCaseResult] = field(
        default_factory=list
    )
    metadata: dict[str, Any] = field(
        default_factory=dict
    )

    @property
    def total_cases(self) -> int:
        return len(self.results)