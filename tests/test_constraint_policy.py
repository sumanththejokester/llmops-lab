import pytest

from app.models.constraint_policy import ConstraintRoutingPolicy
from app.models.router import ModelRoute, RoutingRequest


@pytest.fixture
def policy():
    return ConstraintRoutingPolicy()


@pytest.fixture
def routes():
    return [
        ModelRoute(
            model="qwen3:4b",
            provider="ollama",
            priority=10,
            metadata={
                "quality_score": 0.92,
                "expected_latency_ms": 1800,
            },
        ),
        ModelRoute(
            model="small-model",
            provider="ollama",
            priority=5,
            metadata={
                "quality_score": 0.72,
                "expected_latency_ms": 700,
            },
        ),
    ]


def test_selects_route_meeting_quality_constraint(
    policy,
    routes,
):
    request = RoutingRequest(
        prompt="Hello",
        min_quality=0.85,
    )

    selected = policy.select(
        request,
        routes,
    )

    assert selected.model == "qwen3:4b"


def test_rejects_routes_below_quality_constraint(
    policy,
    routes,
):
    request = RoutingRequest(
        prompt="Hello",
        min_quality=0.80,
    )

    selected = policy.select(
        request,
        routes,
    )

    assert selected.model == "qwen3:4b"


def test_selects_fast_route_when_quality_allows_it(
    policy,
    routes,
):
    request = RoutingRequest(
        prompt="Hello",
        min_quality=0.70,
        max_latency_ms=1000,
    )

    selected = policy.select(
        request,
        routes,
    )

    assert selected.model == "small-model"


def test_rejects_route_above_latency_limit(
    policy,
    routes,
):
    request = RoutingRequest(
        prompt="Hello",
        min_quality=0.85,
        max_latency_ms=1000,
    )

    with pytest.raises(
        ValueError,
        match="satisfy the requested constraints",
    ):
        policy.select(
            request,
            routes,
        )


def test_rejects_route_without_required_quality_metadata(
    policy,
):
    routes = [
        ModelRoute(
            model="unknown-quality-model",
            metadata={
                "expected_latency_ms": 500,
            },
        )
    ]

    request = RoutingRequest(
        prompt="Hello",
        min_quality=0.80,
    )

    with pytest.raises(
        ValueError,
        match="satisfy the requested constraints",
    ):
        policy.select(
            request,
            routes,
        )


def test_rejects_route_without_required_latency_metadata(
    policy,
):
    routes = [
        ModelRoute(
            model="unknown-latency-model",
            metadata={
                "quality_score": 0.95,
            },
        )
    ]

    request = RoutingRequest(
        prompt="Hello",
        max_latency_ms=1000,
    )

    with pytest.raises(
        ValueError,
        match="satisfy the requested constraints",
    ):
        policy.select(
            request,
            routes,
        )


def test_no_constraints_uses_priority(
    policy,
    routes,
):
    request = RoutingRequest(
        prompt="Hello",
    )

    selected = policy.select(
        request,
        routes,
    )

    assert selected.model == "qwen3:4b"


def test_disabled_routes_are_ignored(
    policy,
):
    routes = [
        ModelRoute(
            model="disabled-model",
            priority=100,
            enabled=False,
            metadata={
                "quality_score": 1.0,
                "expected_latency_ms": 1,
            },
        ),
        ModelRoute(
            model="enabled-model",
            priority=10,
            enabled=True,
            metadata={
                "quality_score": 0.80,
                "expected_latency_ms": 500,
            },
        ),
    ]

    selected = policy.select(
        RoutingRequest(prompt="Hello"),
        routes,
    )

    assert selected.model == "enabled-model"