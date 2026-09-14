from typing import Any

from app.models.registry import ModelRegistry
from app.models.router import ModelRoute, RoutingRequest
from app.models.router_service import ModelRouter


def build_default_registry() -> ModelRegistry:
    registry = ModelRegistry()

    registry.register(
        ModelRoute(
            model="qwen3:4b",
            provider="ollama",
            priority=10,
            enabled=True,
            metadata={
                "quality_score": 0.90,
                "expected_latency_ms": 15000,
            },
        )
    )
    
    registry.register(
        ModelRoute(
            model="llama3.2:3b",
            provider="ollama",
            priority=8,
            enabled=True,
            metadata={
                "quality_score": 0.80,
                "expected_latency_ms": 18000,
            },
        )
    )

    return registry


def get_routing_summary() -> dict[str, Any]:
    registry = build_default_registry()
    router = ModelRouter(registry)

    routes = registry.list()

    request = RoutingRequest(
        prompt="Explain what LLMOps is.",
        task_type="general",
        min_quality=0.80,
        max_latency_ms=20000,
    )

    decision = router.route(request)

    return {
        "routes": [
            {
                "model": route.model,
                "provider": route.provider,
                "priority": route.priority,
                "enabled": route.enabled,
                "quality_score": route.metadata.get(
                    "quality_score"
                ),
                "expected_latency_ms": route.metadata.get(
                    "expected_latency_ms"
                ),
            }
            for route in routes
        ],
        "decision": {
            "model": decision.model,
            "provider": decision.provider,
            "reason": decision.reason,
            "metadata": decision.metadata,
        },
    }