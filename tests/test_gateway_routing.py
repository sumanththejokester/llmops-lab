from unittest.mock import MagicMock

from app.models.gateway import ModelGateway
from app.models.registry import ModelRegistry
from app.models.router import ModelRoute, RoutingRequest
from app.models.router_service import ModelRouter


def build_gateway():
    registry = ModelRegistry(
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

    router = ModelRouter(registry)

    logger = MagicMock()

    gateway = ModelGateway(
        run_logger=logger,
        router=router,
    )

    return gateway, logger


def test_gateway_requires_router_for_routed_generation():
    gateway = ModelGateway(
        run_logger=MagicMock()
    )

    try:
        gateway.generate_routed(
            prompt="Hello"
        )
    except ValueError as exc:
        assert "ModelRouter" in str(exc)
    else:
        raise AssertionError(
            "Expected ValueError"
        )


def test_gateway_routed_generation_uses_router():
    gateway, _ = build_gateway()

    fake_generation = MagicMock()

    fake_generation.text = "Hello"
    fake_generation.model = "qwen3:4b"
    fake_generation.provider = "ollama"
    fake_generation.latency_ms = 10.0
    fake_generation.prompt_tokens = 5
    fake_generation.completion_tokens = 2
    fake_generation.tokens_per_second = 20.0
    fake_generation.load_duration_ms = None
    fake_generation.prompt_eval_duration_ms = None
    fake_generation.eval_duration_ms = None
    fake_generation.timestamp = None

    provider = gateway.providers["ollama"]

    provider.generate = MagicMock(
        return_value=fake_generation
    )

    result = gateway.generate_routed(
        prompt="Hello"
    )

    assert result.generation is fake_generation
    assert (
        result.routing_decision.model
        == "qwen3:4b"
    )
    assert (
        result.routing_decision.provider
        == "ollama"
    )

    provider.generate.assert_called_once()


def test_gateway_routed_generation_honors_preferred_model():
    gateway, _ = build_gateway()

    fake_generation = MagicMock()

    fake_generation.text = "Hello"
    fake_generation.model = "small-model"
    fake_generation.provider = "ollama"
    fake_generation.latency_ms = 10.0
    fake_generation.prompt_tokens = 5
    fake_generation.completion_tokens = 2
    fake_generation.tokens_per_second = 20.0
    fake_generation.load_duration_ms = None
    fake_generation.prompt_eval_duration_ms = None
    fake_generation.eval_duration_ms = None
    fake_generation.timestamp = None

    provider = gateway.providers["ollama"]

    provider.generate = MagicMock(
        return_value=fake_generation
    )

    result = gateway.generate_routed(
        prompt="Hello",
        routing_request=RoutingRequest(
            prompt="Hello",
            preferred_model="small-model",
        ),
    )

    assert (
        result.routing_decision.model
        == "small-model"
    )

    provider.generate.assert_called_once()

    call_kwargs = provider.generate.call_args.kwargs

    assert call_kwargs["model"] == "small-model"