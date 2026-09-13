from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class BenchmarkModel:
    model: str
    provider: str = "ollama"

    generation_kwargs: dict[str, Any] = field(
        default_factory=dict
    )


@dataclass
class BenchmarkCaseResult:
    case_id: str

    model: str
    provider: str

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
class BenchmarkResult:
    benchmark_id: str

    results: list[BenchmarkCaseResult] = field(
        default_factory=list
    )

    metadata: dict[str, Any] = field(
        default_factory=dict
    )

    @property
    def total_cases(self) -> int:
        return len(self.results)