import pytest

from app.models.registry import ModelRegistry
from app.models.router import ModelRoute, RoutingRequest
from app.models.router_service import ModelRouter


@pytest.fixture
def registry():
    return ModelRegistry(
        [
            ModelRoute(
                model="qwen3:4b",
                provider="ollama",
                priority=10,
            ),
            ModelRoute(
                model="small-model",
                provider="ollama",
                priority=5,
            ),
        ]
    )


def test_router_selects_highest_priority_model(registry):
    router = ModelRouter(registry)

    request = RoutingRequest(
        prompt="Hello",
    )

    decision = router.route(request)

    assert decision.model == "qwen3:4b"
    assert decision.provider == "ollama"


def test_router_selects_preferred_model(registry):
    router = ModelRouter(registry)

    request = RoutingRequest(
        prompt="Hello",
        preferred_model="small-model",
    )

    decision = router.route(request)

    assert decision.model == "small-model"


def test_router_selects_preferred_provider(registry):
    router = ModelRouter(registry)

    request = RoutingRequest(
        prompt="Hello",
        preferred_provider="ollama",
    )

    decision = router.route(request)

    assert decision.provider == "ollama"


def test_router_ignores_disabled_models():
    registry = ModelRegistry(
        [
            ModelRoute(
                model="disabled-model",
                provider="ollama",
                priority=100,
                enabled=False,
            ),
            ModelRoute(
                model="qwen3:4b",
                provider="ollama",
                priority=10,
                enabled=True,
            ),
        ]
    )

    router = ModelRouter(registry)

    decision = router.route(
        RoutingRequest(prompt="Hello")
    )

    assert decision.model == "qwen3:4b"


def test_router_fails_when_no_models_are_available():
    registry = ModelRegistry()

    router = ModelRouter(registry)

    with pytest.raises(
        ValueError,
        match="No enabled model routes",
    ):
        router.route(
            RoutingRequest(prompt="Hello")
        )


def test_router_includes_task_type_metadata(registry):
    router = ModelRouter(registry)

    request = RoutingRequest(
        prompt="Summarize this",
        task_type="summarization",
    )

    decision = router.route(request)

    assert decision.metadata["task_type"] == "summarization"


def test_router_includes_route_metadata():
    registry = ModelRegistry(
        [
            ModelRoute(
                model="qwen3:4b",
                provider="ollama",
                priority=10,
                metadata={
                    "quality_score": 0.9,
                    "expected_latency_ms": 1000,
                },
            )
        ]
    )

    router = ModelRouter(registry)

    decision = router.route(
        RoutingRequest(prompt="Hello")
    )

    assert decision.metadata["route_metadata"][
        "quality_score"
    ] == 0.9


def test_router_provides_reason(registry):
    router = ModelRouter(registry)

    decision = router.route(
        RoutingRequest(
            prompt="Hello",
            preferred_model="small-model",
        )
    )

    assert "preferred model" in decision.reason.lower()
    
def test_router_uses_quality_constraint(registry):
    registry.register(
        ModelRoute(
            model="high-quality-model",
            provider="ollama",
            priority=1,
            metadata={
                "quality_score": 0.95,
                "expected_latency_ms": 1000,
            },
        )
    )

    router = ModelRouter(registry)

    decision = router.route(
        RoutingRequest(
            prompt="Hello",
            min_quality=0.90,
        )
    )

    assert decision.model == "high-quality-model"
    assert decision.metadata["policy"] == "ConstraintRoutingPolicy"


def test_router_uses_latency_constraint(registry):
    registry.register(
        ModelRoute(
            model="fast-model",
            provider="ollama",
            priority=1,
            metadata={
                "quality_score": 0.80,
                "expected_latency_ms": 500,
            },
        )
    )

    decision = ModelRouter(registry).route(
        RoutingRequest(
            prompt="Hello",
            max_latency_ms=700,
        )
    )

    assert decision.model == "fast-model"


def test_router_preference_and_constraints_work_together():
    registry = ModelRegistry(
        [
            ModelRoute(
                model="preferred-model",
                provider="ollama",
                priority=1,
                metadata={
                    "quality_score": 0.95,
                    "expected_latency_ms": 1000,
                },
            ),
            ModelRoute(
                model="better-priority-model",
                provider="ollama",
                priority=10,
                metadata={
                    "quality_score": 0.90,
                    "expected_latency_ms": 1000,
                },
            ),
        ]
    )

    router = ModelRouter(registry)

    decision = router.route(
        RoutingRequest(
            prompt="Hello",
            preferred_model="preferred-model",
            min_quality=0.90,
        )
    )

    assert decision.model == "preferred-model"
    assert decision.metadata["policy"] == "ConstraintRoutingPolicy"