from datetime import datetime, timezone

from app.models.catalog import build_model_catalog
from app.models.discovery import OllamaDiscovery


class Response:
    def __init__(self, payload, status=200): self.payload, self.status_code = payload, status
    @property
    def is_success(self): return self.status_code < 400
    def raise_for_status(self):
        if self.status_code >= 400: raise RuntimeError("http failure")
    def json(self): return self.payload


class Client:
    calls = []
    def __init__(self, **kwargs): self.kwargs = kwargs
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def get(self, path):
        self.calls.append(path)
        if path == "/api/tags":
            return Response({"models": [{"name": "custom:1b", "size": 123, "digest": "abc", "details": {"parameter_size": "1B", "quantization_level": "Q4_K_M"}}]})
        return Response({"models": [{"name": "custom:1b"}]})


def test_ollama_discovery_uses_metadata_and_cache():
    Client.calls = []
    discovery = OllamaDiscovery("http://ollama", client_factory=Client)
    first = discovery.discover()
    second = discovery.discover()
    assert first.models[0].model == "custom:1b"
    assert first.models[0].size_bytes == 123
    assert first.models[0].quantization == "Q4_K_M"
    assert second.from_cache is True
    assert Client.calls == ["/api/tags", "/api/ps"]


def test_catalog_discovery_preserves_policy_and_exposes_unconfigured_model():
    catalog = build_model_catalog(discovery=OllamaDiscovery("http://ollama", client_factory=Client), refresh_discovery=True)
    discovered = catalog.get("ollama", "custom:1b")
    assert discovered.enabled is False
    assert discovered.disabled_reason == "discovered_not_configured"
    assert catalog.get("ollama", "qwen3:4b").enabled is True


def test_unavailable_discovery_does_not_remove_configured_routes():
    class Broken:
        def __init__(self, **kwargs): raise OSError("offline")
    catalog = build_model_catalog(discovery=OllamaDiscovery("http://offline", client_factory=Broken))
    assert catalog.get("ollama", "qwen3:4b").enabled is True
