"""Read-only provider model discovery.

Discovery is deliberately separate from generation and never downloads or
invokes a model.  The Ollama API is treated as untrusted provider metadata;
callers decide whether a discovered model is enabled for routing.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import threading
import time
from typing import Any, Callable

import httpx


@dataclass(frozen=True)
class DiscoveredModel:
    provider: str
    model: str
    available: bool
    source: str
    discovered_at: datetime
    tags: tuple[str, ...] = ()
    size_bytes: int | None = None
    parameter_size: str | None = None
    quantization: str | None = None
    digest: str | None = None
    details: dict[str, Any] | None = None
    disabled_reason: str | None = None

    def metadata(self) -> dict[str, Any]:
        return {
            "discovery_source": self.source,
            "discovered_at": self.discovered_at.isoformat(),
            "available": self.available,
            "tags": list(self.tags),
            "size_bytes": self.size_bytes,
            "parameter_size": self.parameter_size,
            "quantization": self.quantization,
            "digest": self.digest,
            "details": dict(self.details or {}),
            "disabled_reason": self.disabled_reason,
        }


@dataclass(frozen=True)
class DiscoveryResult:
    models: tuple[DiscoveredModel, ...]
    available: bool
    source: str
    discovered_at: datetime
    error: str | None = None
    from_cache: bool = False


class OllamaDiscovery:
    """Cached `/api/tags` and `/api/ps` discovery with bounded timeouts."""

    def __init__(self, host: str, timeout_seconds: float = 2.0, ttl_seconds: float = 30.0,
                 client_factory: Callable[..., Any] | None = None):
        self.host = host.rstrip("/")
        self.timeout_seconds = max(0.05, timeout_seconds)
        self.ttl_seconds = max(0.0, ttl_seconds)
        self._client_factory = client_factory or httpx.Client
        self._lock = threading.RLock()
        self._cached: DiscoveryResult | None = None
        self._cached_monotonic = 0.0

    def discover(self, *, refresh: bool = False) -> DiscoveryResult:
        with self._lock:
            if (not refresh and self._cached is not None and
                    time.monotonic() - self._cached_monotonic <= self.ttl_seconds):
                return DiscoveryResult(**{**self._cached.__dict__, "from_cache": True})
            result = self._fetch()
            self._cached = result
            self._cached_monotonic = time.monotonic()
            return result

    def _fetch(self) -> DiscoveryResult:
        now = datetime.now(timezone.utc)
        try:
            with self._client_factory(base_url=self.host, timeout=self.timeout_seconds) as client:
                tags_response = client.get("/api/tags")
                tags_response.raise_for_status()
                tags_payload = tags_response.json()
                ps_models: set[str] = set()
                try:
                    ps_response = client.get("/api/ps")
                    if ps_response.is_success:
                        ps_models = {str(item.get("name")) for item in ps_response.json().get("models", []) if item.get("name")}
                except (httpx.HTTPError, ValueError, TypeError):
                    # `/api/ps` is optional for older Ollama versions.
                    pass
            models: list[DiscoveredModel] = []
            for item in tags_payload.get("models", []):
                if not isinstance(item, dict) or not item.get("name"):
                    continue
                details = item.get("details") if isinstance(item.get("details"), dict) else {}
                name = str(item["name"])
                models.append(DiscoveredModel(
                    provider="ollama", model=name, available=True, source="ollama:/api/tags",
                    discovered_at=now, tags=(name,), size_bytes=item.get("size"),
                    parameter_size=details.get("parameter_size"),
                    quantization=details.get("quantization_level"), digest=item.get("digest"),
                    details={**details, "runtime_loaded": name in ps_models},
                ))
            return DiscoveryResult(tuple(models), True, "ollama:/api/tags", now)
        except (httpx.HTTPError, ValueError, TypeError, OSError) as exc:
            return DiscoveryResult((), False, "ollama:/api/tags", now,
                                   f"{type(exc).__name__}: Ollama discovery unavailable")
