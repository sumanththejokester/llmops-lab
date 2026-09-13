import pytest

from app.models.router import (
    ModelRoute,
    RoutingDecision,
    RoutingRequest,
)


def test_model_route_defaults():
    route = ModelRoute(
        model="qwen3:4b",
    )

    assert route.model == "qwen3:4b"
    assert route.provider == "ollama"
    assert route.priority == 0
    assert route.enabled is True
    assert route.metadata == {}


def test_model_route_supports_metadata():
    route = ModelRoute(
        model="qwen3:4b",
        provider="ollama",
        priority=10,
        metadata={
            "quality_tier": "standard",
            "local": True,
        },
    )

    assert route.priority == 10
    assert route.metadata["quality_tier"] == "standard"
    assert route.metadata["local"] is True


def test_routing_request_defaults():
    request = RoutingRequest(
        prompt="What is the capital of France?",
    )

    assert request.prompt == "What is the capital of France?"
    assert request.task_type == "general"
    assert request.min_quality is None
    assert request.max_latency_ms is None
    assert request.preferred_provider is None
    assert request.preferred_model is None
    assert request.metadata == {}


def test_routing_request_supports_constraints():
    request = RoutingRequest(
        prompt="Write Python code.",
        task_type="coding",
        min_quality=0.8,
        max_latency_ms=5000,
        preferred_provider="ollama",
        preferred_model="qwen3:4b",
    )

    assert request.task_type == "coding"
    assert request.min_quality == 0.8
    assert request.max_latency_ms == 5000
    assert request.preferred_provider == "ollama"
    assert request.preferred_model == "qwen3:4b"


def test_routing_decision():
    decision = RoutingDecision(
        model="qwen3:4b",
        provider="ollama",
        reason="Selected highest-priority enabled model.",
    )

    assert decision.model == "qwen3:4b"
    assert decision.provider == "ollama"
    assert decision.reason == (
        "Selected highest-priority enabled model."
    )


def test_model_route_is_immutable():
    route = ModelRoute(
        model="qwen3:4b",
    )

    with pytest.raises(AttributeError):
        route.model = "other-model"


def test_routing_request_is_immutable():
    request = RoutingRequest(
        prompt="test",
    )

    with pytest.raises(AttributeError):
        request.prompt = "changed"


def test_routing_decision_is_immutable():
    decision = RoutingDecision(
        model="qwen3:4b",
        provider="ollama",
        reason="test",
    )

    with pytest.raises(AttributeError):
        decision.model = "other-model"