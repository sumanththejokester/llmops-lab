from app.dashboard.routing_data import (
    build_default_registry,
    get_routing_summary,
)


def test_build_default_registry():
    registry = build_default_registry()

    routes = registry.list()

    assert len(routes) == 2
    assert registry.get("qwen3:4b", "ollama").enabled is True
    assert registry.get("llama3.2:3b", "ollama").enabled is True
    assert routes[0].model == "qwen3:4b"
    assert routes[0].provider == "ollama"
    assert routes[0].priority == 10
    assert routes[0].enabled is True
    assert routes[0].metadata["quality_score"] == 0.90
    assert routes[0].metadata["expected_latency_ms"] == 15000


def test_get_routing_summary():
    summary = get_routing_summary()

    assert len(summary["routes"]) == 2
    
    models = {
        route["model"]
        for route in summary["routes"]
    }

    assert models == {"qwen3:4b", "llama3.2:3b"}

    route = summary["routes"][0]

    assert route["model"] == "qwen3:4b"
    assert route["provider"] == "ollama"
    assert route["quality_score"] == 0.90
    assert route["expected_latency_ms"] == 15000

    decision = summary["decision"]

    assert decision["model"] == "qwen3:4b"
    assert decision["provider"] == "ollama"
    assert "constraints" in decision["reason"]