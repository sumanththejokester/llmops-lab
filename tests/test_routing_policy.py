import pytest

from app.models.router import ModelRoute, RoutingRequest
from app.models.routing_policy import (
    PreferredModelRoutingPolicy,
    PriorityRoutingPolicy,
)


@pytest.fixture
def routes():
    return [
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
        ModelRoute(
            model="disabled-model",
            provider="ollama",
            priority=100,
            enabled=False,
        ),
    ]


def test_priority_policy_selects_highest_priority_enabled_route(routes):
    policy = PriorityRoutingPolicy()

    request = RoutingRequest(prompt="Hello")

    selected = policy.select(request, routes)

    assert selected.model == "qwen3:4b"


def test_priority_policy_ignores_disabled_routes(routes):
    policy = PriorityRoutingPolicy()

    request = RoutingRequest(prompt="Hello")

    selected = policy.select(request, routes)

    assert selected.model != "disabled-model"


def test_priority_policy_fails_when_no_routes_are_enabled():
    policy = PriorityRoutingPolicy()

    routes = [
        ModelRoute(
            model="qwen3:4b",
            enabled=False,
        )
    ]

    request = RoutingRequest(prompt="Hello")

    with pytest.raises(ValueError, match="No enabled model routes"):
        policy.select(request, routes)


def test_preferred_model_is_selected(routes):
    policy = PreferredModelRoutingPolicy()

    request = RoutingRequest(
        prompt="Hello",
        preferred_model="small-model",
    )

    selected = policy.select(request, routes)

    assert selected.model == "small-model"


def test_preferred_provider_is_selected(routes):
    policy = PreferredModelRoutingPolicy()

    request = RoutingRequest(
        prompt="Hello",
        preferred_provider="ollama",
    )

    selected = policy.select(request, routes)

    assert selected.provider == "ollama"


def test_preferred_model_and_provider_are_both_honored():
    policy = PreferredModelRoutingPolicy()

    routes = [
        ModelRoute(
            model="qwen3:4b",
            provider="ollama",
            priority=10,
        ),
        ModelRoute(
            model="qwen3:4b",
            provider="other-provider",
            priority=20,
        ),
    ]

    request = RoutingRequest(
        prompt="Hello",
        preferred_model="qwen3:4b",
        preferred_provider="ollama",
    )

    selected = policy.select(request, routes)

    assert selected.model == "qwen3:4b"
    assert selected.provider == "ollama"


def test_preferred_model_falls_back_to_priority(routes):
    policy = PreferredModelRoutingPolicy()

    request = RoutingRequest(
        prompt="Hello",
        preferred_model="does-not-exist",
    )

    selected = policy.select(request, routes)

    assert selected.model == "qwen3:4b"


def test_preferred_provider_falls_back_to_priority_when_unavailable(routes):
    policy = PreferredModelRoutingPolicy()

    request = RoutingRequest(
        prompt="Hello",
        preferred_provider="does-not-exist",
    )

    selected = policy.select(request, routes)

    assert selected.model == "qwen3:4b"