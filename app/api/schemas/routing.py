from typing import Any

from pydantic import Field

from app.api.schemas.common import ApiModel


class RoutingRequest(ApiModel):
    prompt: str = Field(min_length=1, max_length=20000)
    task_type: str = Field(default="general", min_length=1, max_length=100)
    min_quality: float | None = Field(default=None, ge=0, le=1)
    max_latency_ms: float | None = Field(default=None, gt=0)
    preferred_provider: str | None = None
    preferred_model: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class RoutingDecisionResponse(ApiModel):
    model: str
    provider: str
    reason: str
    metadata: dict[str, Any]
