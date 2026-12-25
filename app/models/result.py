from dataclasses import dataclass
from datetime import datetime


@dataclass
class GenerationResult:
    text: str

    model: str
    provider: str

    latency_ms: float

    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None
    requested_model: str | None = None
    actual_model: str | None = None
    finish_reason: str | None = None
    reasoning: str | None = None
    reasoning_tokens: int | None = None
    provider_metadata: dict[str, object] | None = None

    load_duration_ms: float | None = None
    prompt_eval_duration_ms: float | None = None
    eval_duration_ms: float | None = None

    timestamp: datetime | None = None

    @property
    def tokens_per_second(self) -> float | None:
        if (
            self.completion_tokens is None
            or self.eval_duration_ms is None
            or self.eval_duration_ms == 0
        ):
            return None

        return self.completion_tokens / (
            self.eval_duration_ms / 1000
        )
