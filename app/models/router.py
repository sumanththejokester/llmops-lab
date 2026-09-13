from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ModelRoute:
    model: str
    provider: str = "ollama"
    priority: int = 0
    enabled: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class RoutingRequest:
    prompt: str
    task_type: str = "general"
    min_quality: float | None = None
    max_latency_ms: float | None = None
    preferred_provider: str | None = None
    preferred_model: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class RoutingDecision:
    model: str
    provider: str
    reason: str
    metadata: dict[str, Any] = field(default_factory=dict)