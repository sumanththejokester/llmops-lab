import pytest

from app.models.registry import ModelRegistry
from app.models.router import ModelRoute


def test_registry_starts_empty():
    registry = ModelRegistry()

    assert len(registry) == 0
    assert registry.list() == []


def test_registry_registers_route():
    registry = ModelRegistry()

    route = ModelRoute(
        model="qwen3:4b",
        provider="ollama",
    )

    registry.register(route)

    assert len(registry) == 1
    assert registry.get("qwen3:4b") == route


def test_registry_registers_multiple_routes():
    routes = [
        ModelRoute(
            model="qwen3:4b",
            provider="ollama",
        ),
        ModelRoute(
            model="small-model",
            provider="ollama",
        ),
    ]

    registry = ModelRegistry(routes)

    assert len(registry) == 2


def test_registry_rejects_duplicate_route():
    registry = ModelRegistry()

    route = ModelRoute(
        model="qwen3:4b",
        provider="ollama",
    )

    registry.register(route)

    with pytest.raises(
        ValueError,
        match="already registered",
    ):
        registry.register(route)


def test_registry_get_supports_multiple_providers():
    registry = ModelRegistry(
        [
            ModelRoute(
                model="same-model",
                provider="ollama",
            ),
            ModelRoute(
                model="same-model",
                provider="other",
            ),
        ]
    )

    ollama_route = registry.get(
        "same-model",
        provider="ollama",
    )

    other_route = registry.get(
        "same-model",
        provider="other",
    )

    assert ollama_route.provider == "ollama"
    assert other_route.provider == "other"


def test_registry_get_missing_model_fails():
    registry = ModelRegistry()

    with pytest.raises(
        KeyError,
        match="was not found",
    ):
        registry.get("does-not-exist")


def test_registry_filters_by_provider():
    registry = ModelRegistry(
        [
            ModelRoute(
                model="qwen3:4b",
                provider="ollama",
            ),
            ModelRoute(
                model="other-model",
                provider="other",
            ),
        ]
    )

    routes = registry.list(provider="ollama")

    assert len(routes) == 1
    assert routes[0].model == "qwen3:4b"


def test_registry_filters_enabled_routes():
    registry = ModelRegistry(
        [
            ModelRoute(
                model="enabled-model",
                enabled=True,
            ),
            ModelRoute(
                model="disabled-model",
                enabled=False,
            ),
        ]
    )

    routes = registry.list(enabled_only=True)

    assert len(routes) == 1
    assert routes[0].model == "enabled-model"


def test_registry_remove():
    registry = ModelRegistry(
        [
            ModelRoute(
                model="qwen3:4b",
                provider="ollama",
            )
        ]
    )

    registry.remove("qwen3:4b")

    assert len(registry) == 0

    with pytest.raises(KeyError):
        registry.get("qwen3:4b")