"""Verify Redis-backed coordination and cache semantics using a unique namespace."""
from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

from app.core.coordination import CacheCoordinator, build_coordination_backend


def main() -> int:
    namespace = f"phase4e-{uuid4().hex}"
    settings = SimpleNamespace(
        coordination_backend="redis",
        coordination_failure_mode="fail_closed",
        redis_url="redis://127.0.0.1:6379/0",
        redis_timeout=2.0,
        coordination_namespace=namespace,
    )
    backend = build_coordination_backend(settings)
    assert backend.health()
    backend.cache_set("retrieval:doc:one", {"chunk": "one"}, 30)
    assert backend.cache_get("retrieval:doc:one")["chunk"] == "one"
    assert backend.cache_delete_prefix("retrieval:doc:") == 1
    assert backend.cache_get("retrieval:doc:one") is None
    coordinator = CacheCoordinator(backend, ttl_seconds=30, lock_seconds=2, wait_seconds=1, fail_open=False)
    value, cached = coordinator.get_or_compute("retrieval:doc:two", lambda: {"chunk": "two"})
    assert value["chunk"] == "two" and not cached
    value, cached = coordinator.get_or_compute("retrieval:doc:two", lambda: {"chunk": "wrong"})
    assert value["chunk"] == "two" and cached
    backend.acquire_rate_slot("provider", 1, 60, 0)
    try:
        backend.acquire_rate_slot("provider", 1, 60, 0)
    except TimeoutError:
        pass
    else:
        raise AssertionError("Redis rate limit admitted a second request")
    with backend.acquire_permit("inference", 1, 5, 0):
        assert backend.health()
    backend.set_cooldown("ollama", 1, "verification")
    assert backend.cooldown_remaining("ollama") > 0
    print(f"namespace={namespace}")
    print("health=verified cache_invalidation=verified rate_limit=verified permit=verified cooldown=verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
