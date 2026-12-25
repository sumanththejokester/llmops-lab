from app.core.config import settings
from app.dashboard.routing_data import (
    build_default_registry,
    get_routing_summary,
)
from app.models.groq_provider import GROQ_FREE_MODELS
from app.models.catalog import build_model_catalog


def test_build_default_registry():
    registry = build_default_registry()

    routes = registry.list()

    assert len(routes) == 8
    assert registry.get("qwen3:4b", "ollama").enabled is True
    assert registry.get("llama3.2:3b", "ollama").enabled is True
    for model in GROQ_FREE_MODELS:
        assert registry.get(model, "groq").enabled is bool(
            settings.groq_api_key
            and settings.groq_free_eligibility_verified
        )
    assert registry.get("openrouter/free", "openrouter").enabled is bool(
        settings.openrouter_api_key
        and settings.openrouter_free_eligibility_verified
    )
    assert routes[0].model == "qwen3:4b"
    assert routes[0].provider == "ollama"
    assert routes[0].priority == 10
    assert routes[0].enabled is True
    assert routes[0].metadata["quality_score"] == 0.90
    assert routes[0].metadata["expected_latency_ms"] == 15000


def test_get_routing_summary():
    summary = get_routing_summary()

    assert len(summary["routes"]) == 8
    
    models = {
        route["model"]
        for route in summary["routes"]
    }

    assert models == {
        "qwen3:4b",
        "qwen3:8b",
        "llama3.2:3b",
        *GROQ_FREE_MODELS,
        "openrouter/free",
    }

    route = summary["routes"][0]

    assert route["model"] == "qwen3:4b"
    assert route["provider"] == "ollama"
    assert route["quality_score"] == 0.90
    assert route["expected_latency_ms"] == 15000

    decision = summary["decision"]

    assert decision["model"] == "qwen3:4b"
    assert decision["provider"] == "ollama"
    assert "constraints" in decision["reason"]


def test_catalog_is_authoritative_for_routes():
    catalog = build_model_catalog()
    registry = build_default_registry()

    assert {(spec.provider, spec.model) for spec in catalog.list()} == {
        (route.provider, route.model) for route in registry.list()
    }
    assert catalog.get("openrouter", "openrouter/free").free_eligibility == (
        "provider_documentation"
    )
    assert catalog.get("openrouter", "openrouter/free").eligibility_verified is False
