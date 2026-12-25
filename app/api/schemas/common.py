from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ApiModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class GenerationOptions(ApiModel):
    temperature: float | None = Field(default=None, ge=0)
    max_tokens: int | None = Field(default=None, gt=0, le=4096)
    top_p: float | None = Field(default=None, gt=0, le=1)
    stop: list[str] | None = None
    seed: int | None = None
    think: bool | None = None


class ExecutionMetadata(ApiModel):
    request_id: str | None = None
    run_id: str | None = None
    trace_id: str | None = None
    requested_model: str | None = None
    actual_model: str | None = None
    provider: str | None = None
    latency_ms: float | None = None
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None
    reasoning_tokens: int | None = None
    finish_reason: str | None = None
    status: str = "success"
