"""Local and Redis-backed coordination primitives.

Redis mode is deliberately fail-closed for request admission and inference
permits. It never silently falls back to process-local coordination.
"""

from __future__ import annotations

import json
import threading
import time
import uuid
from abc import ABC, abstractmethod
from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import Any, Callable

from app.core.rate_limiter import RateLimiter


class CoordinationUnavailable(RuntimeError):
    """The selected coordination backend could not complete an operation."""


class CoordinationBackend(ABC):
    """Contract shared by explicit local and Redis coordination backends."""

    backend_name: str

    @abstractmethod
    def acquire_rate_slot(
        self,
        key: str,
        max_requests: int,
        window_seconds: float,
        max_wait_seconds: float | None,
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    def acquire_permit(
        self,
        key: str,
        limit: int,
        lease_seconds: float,
        max_wait_seconds: float | None,
    ) -> "CoordinationPermit":
        raise NotImplementedError

    @abstractmethod
    def cooldown_remaining(self, provider: str) -> float:
        raise NotImplementedError

    @abstractmethod
    def set_cooldown(self, provider: str, seconds: float, reason: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def cache_get(self, key: str) -> Any | None:
        raise NotImplementedError

    @abstractmethod
    def cache_set(self, key: str, value: Any, ttl_seconds: int) -> None:
        raise NotImplementedError

    @abstractmethod
    def cache_delete(self, key: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def cache_delete_prefix(self, prefix: str) -> int:
        raise NotImplementedError

    @abstractmethod
    def acquire_lock(self, key: str, lease_seconds: float) -> str | None:
        raise NotImplementedError

    @abstractmethod
    def release_lock(self, key: str, token: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def health(self) -> bool:
        raise NotImplementedError


@dataclass
class CoordinationPermit(AbstractContextManager):
    backend: CoordinationBackend
    key: str
    token: str
    lease_seconds: float
    released: bool = False

    def renew(self) -> bool:
        return self.backend.renew_permit(self)

    def release(self) -> bool:
        if self.released:
            return False
        self.released = True
        return self.backend.release_permit(self)

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.release()


class LocalCoordinationBackend(CoordinationBackend):
    """Explicit process-local backend preserving pre-Phase-4C behavior."""

    backend_name = "local"

    def __init__(self) -> None:
        self._rate_limiters: dict[tuple[str, int, float], RateLimiter] = {}
        self._rate_lock = threading.Lock()
        self._semaphores: dict[str, threading.BoundedSemaphore] = {}
        self._semaphore_limits: dict[str, int] = {}
        self._semaphore_lock = threading.Lock()
        self._cooldowns: dict[str, tuple[float, str]] = {}
        self._cooldown_lock = threading.Lock()
        self._cache: dict[str, tuple[float, Any]] = {}
        self._cache_lock = threading.Lock()
        self._locks: dict[str, tuple[threading.Lock, str | None]] = {}
        self._locks_guard = threading.Lock()

    def acquire_rate_slot(self, key, max_requests, window_seconds, max_wait_seconds):
        limiter_key = (key, max_requests, window_seconds)
        with self._rate_lock:
            limiter = self._rate_limiters.setdefault(
                limiter_key,
                RateLimiter(max_requests, window_seconds),
            )
        limiter.acquire(max_wait_seconds)

    def acquire_permit(self, key, limit, lease_seconds, max_wait_seconds):
        if limit <= 0:
            raise ValueError("limit must be positive.")
        with self._semaphore_lock:
            semaphore = self._semaphores.setdefault(
                key,
                threading.BoundedSemaphore(limit),
            )
            self._semaphore_limits.setdefault(key, limit)
        started = time.monotonic()
        wait = None if max_wait_seconds is None else max(0.0, max_wait_seconds)
        if not semaphore.acquire(timeout=wait):
            raise TimeoutError(f"Permit unavailable for {key}.")
        return LocalPermit(
            self,
            key,
            uuid.uuid4().hex,
            lease_seconds,
            semaphore=semaphore,
        )

    def release_permit(self, permit):
        if isinstance(permit, LocalPermit):
            permit.semaphore.release()
            return True
        return False

    def renew_permit(self, permit):
        return isinstance(permit, LocalPermit) and not permit.released

    def cooldown_remaining(self, provider):
        with self._cooldown_lock:
            item = self._cooldowns.get(provider)
            if item is None:
                return 0.0
            remaining = max(item[0] - time.monotonic(), 0.0)
            if remaining == 0.0:
                self._cooldowns.pop(provider, None)
            return remaining

    def set_cooldown(self, provider, seconds, reason):
        with self._cooldown_lock:
            self._cooldowns[provider] = (time.monotonic() + max(seconds, 0.0), reason)

    def cache_get(self, key):
        with self._cache_lock:
            item = self._cache.get(key)
            if item is None:
                return None
            if item[0] <= time.monotonic():
                self._cache.pop(key, None)
                return None
            return item[1]

    def cache_set(self, key, value, ttl_seconds):
        with self._cache_lock:
            self._cache[key] = (time.monotonic() + ttl_seconds, value)

    def cache_delete(self, key):
        with self._cache_lock:
            self._cache.pop(key, None)

    def cache_delete_prefix(self, prefix):
        with self._cache_lock:
            keys = [key for key in self._cache if key.startswith(prefix)]
            for key in keys:
                self._cache.pop(key, None)
            return len(keys)

    def acquire_lock(self, key, lease_seconds):
        with self._locks_guard:
            lock, owner = self._locks.setdefault(key, (threading.Lock(), None))
        if not lock.acquire(blocking=False):
            return None
        token = uuid.uuid4().hex
        with self._locks_guard:
            self._locks[key] = (lock, token)
        return token

    def release_lock(self, key, token):
        with self._locks_guard:
            item = self._locks.get(key)
            if item is None or item[1] != token:
                return False
            self._locks[key] = (item[0], None)
            item[0].release()
            return True

    def health(self):
        return True


@dataclass
class LocalPermit(CoordinationPermit):
    semaphore: threading.BoundedSemaphore | None = None


class RedisCoordinationBackend(CoordinationBackend):
    backend_name = "redis"

    _RATE_SCRIPT = """
    local now = tonumber(ARGV[1])
    local window = tonumber(ARGV[2])
    local limit = tonumber(ARGV[3])
    redis.call('ZREMRANGEBYSCORE', KEYS[1], 0, now - window)
    local count = redis.call('ZCARD', KEYS[1])
    if count < limit then
      local sequence = redis.call('INCR', KEYS[2])
      redis.call('ZADD', KEYS[1], now, ARGV[4] .. ':' .. sequence)
      redis.call('PEXPIRE', KEYS[1], math.ceil(window * 1000))
      redis.call('PEXPIRE', KEYS[2], math.ceil(window * 1000))
      return {1, 0}
    end
    local oldest = redis.call('ZRANGE', KEYS[1], 0, 0, 'WITHSCORES')[2]
    return {0, math.max((oldest + window) - now, 0)}
    """
    _PERMIT_ACQUIRE_SCRIPT = """
    local now = tonumber(ARGV[1])
    local expiry = tonumber(ARGV[2])
    local limit = tonumber(ARGV[3])
    redis.call('ZREMRANGEBYSCORE', KEYS[1], 0, now)
    if redis.call('ZCARD', KEYS[1]) < limit then
      redis.call('ZADD', KEYS[1], expiry, ARGV[4])
      redis.call('PEXPIRE', KEYS[1], math.ceil((expiry - now) + 1000))
      return 1
    end
    return 0
    """
    _OWNER_RELEASE_SCRIPT = """
    if redis.call('ZSCORE', KEYS[1], ARGV[1]) then
      return redis.call('ZREM', KEYS[1], ARGV[1])
    end
    return 0
    """
    _OWNER_RENEW_SCRIPT = """
    if redis.call('ZSCORE', KEYS[1], ARGV[1]) then
      redis.call('ZADD', KEYS[1], ARGV[2], ARGV[1])
      return 1
    end
    return 0
    """
    _LOCK_RELEASE_SCRIPT = """
    if redis.call('GET', KEYS[1]) == ARGV[1] then
      return redis.call('DEL', KEYS[1])
    end
    return 0
    """

    def __init__(self, url: str, timeout: float, namespace: str):
        try:
            import redis
        except ImportError as exc:
            raise CoordinationUnavailable("redis package is not installed.") from exc
        self.client = redis.Redis.from_url(url, socket_timeout=timeout, socket_connect_timeout=timeout, decode_responses=True)
        self.namespace = namespace.strip(":")

    def _key(self, kind, key):
        return f"{self.namespace}:v1:{kind}:{key}"

    def _call(self, operation: Callable, *args, **kwargs):
        try:
            return operation(*args, **kwargs)
        except Exception as exc:
            raise CoordinationUnavailable(f"Redis coordination operation failed: {type(exc).__name__}") from exc

    def acquire_rate_slot(self, key, max_requests, window_seconds, max_wait_seconds):
        started = time.monotonic()
        member = uuid.uuid4().hex
        while True:
            now = time.time()
            result = self._call(
                self.client.eval,
                self._RATE_SCRIPT,
                2,
                self._key("rate", key),
                self._key("rate-sequence", key),
                now,
                window_seconds,
                max_requests,
                member,
            )
            if int(result[0]) == 1:
                return
            delay = max(float(result[1]), 0.001)
            if max_wait_seconds is not None and time.monotonic() - started + delay > max_wait_seconds:
                raise TimeoutError(f"Rate-limit slot unavailable within {max_wait_seconds:.1f}s.")
            time.sleep(delay)

    def acquire_permit(self, key, limit, lease_seconds, max_wait_seconds):
        token = uuid.uuid4().hex
        started = time.monotonic()
        while True:
            now = time.time() * 1000
            acquired = self._call(
                self.client.eval,
                self._PERMIT_ACQUIRE_SCRIPT,
                1,
                self._key("permit", key),
                now,
                now + lease_seconds * 1000,
                limit,
                token,
            )
            if int(acquired) == 1:
                return CoordinationPermit(self, self._key("permit", key), token, lease_seconds)
            delay = min(0.1, lease_seconds / 4)
            if max_wait_seconds is not None and time.monotonic() - started + delay > max_wait_seconds:
                raise TimeoutError(f"Permit unavailable for {key}.")
            time.sleep(delay)

    def release_permit(self, permit):
        return bool(self._call(self.client.eval, self._OWNER_RELEASE_SCRIPT, 1, permit.key, permit.token))

    def renew_permit(self, permit):
        now = time.time() * 1000
        return bool(self._call(self.client.eval, self._OWNER_RENEW_SCRIPT, 1, permit.key, permit.token, now + permit.lease_seconds * 1000))

    def cooldown_remaining(self, provider):
        try:
            ttl = self.client.pttl(self._key("cooldown", provider))
        except Exception as exc:
            raise CoordinationUnavailable("Redis cooldown lookup failed.") from exc
        return max(ttl / 1000, 0.0)

    def set_cooldown(self, provider, seconds, reason):
        self._call(self.client.set, self._key("cooldown", provider), json.dumps({"reason": reason}), px=max(1, int(seconds * 1000)))

    def cache_get(self, key):
        value = self._call(self.client.get, self._key("cache", key))
        return None if value is None else json.loads(value)

    def cache_set(self, key, value, ttl_seconds):
        self._call(self.client.set, self._key("cache", key), json.dumps(value, separators=(",", ":")), ex=ttl_seconds)

    def cache_delete(self, key):
        self._call(self.client.delete, self._key("cache", key))

    def cache_delete_prefix(self, prefix):
        pattern = self._key("cache", prefix) + "*"
        count = 0
        for key in self._call(self.client.scan_iter, match=pattern, count=100):
            count += int(self._call(self.client.delete, key))
        return count

    def acquire_lock(self, key, lease_seconds):
        token = uuid.uuid4().hex
        acquired = self._call(self.client.set, self._key("lock", key), token, nx=True, px=max(1, int(lease_seconds * 1000)))
        return token if acquired else None

    def release_lock(self, key, token):
        return bool(self._call(self.client.eval, self._LOCK_RELEASE_SCRIPT, 1, self._key("lock", key), token))

    def health(self):
        try:
            return bool(self.client.ping())
        except Exception:
            return False


class BackendRateLimiter:
    """RateLimiter-compatible adapter backed by the selected coordinator."""

    def __init__(self, backend: CoordinationBackend, key: str, max_requests: int, window_seconds: float):
        self.backend = backend
        self.key = key
        self.max_requests = max_requests
        self.window_seconds = window_seconds

    def acquire(self, max_wait_seconds: float | None = None) -> None:
        self.backend.acquire_rate_slot(self.key, self.max_requests, self.window_seconds, max_wait_seconds)

    def reset(self) -> None:
        if isinstance(self.backend, LocalCoordinationBackend):
            return
        raise NotImplementedError("Redis rate windows are time-based and cannot be reset implicitly.")


_LOCAL_BACKEND = LocalCoordinationBackend()


def build_coordination_backend(settings) -> CoordinationBackend:
    backend = settings.coordination_backend.strip().lower()
    if backend == "local":
        return _LOCAL_BACKEND
    if backend == "redis":
        if settings.coordination_failure_mode != "fail_closed":
            raise ValueError("Redis coordination requires LLMOPS_COORDINATION_FAILURE_MODE=fail_closed.")
        return RedisCoordinationBackend(settings.redis_url, settings.redis_timeout, settings.coordination_namespace)
    raise ValueError("LLMOPS_COORDINATION_BACKEND must be 'local' or 'redis'.")


class CacheCoordinator:
    """Cache helper with explicit stampede lock and safe compute-through mode."""

    def __init__(self, backend: CoordinationBackend, *, ttl_seconds: int, lock_seconds: float, wait_seconds: float, fail_open: bool):
        self.backend = backend
        self.ttl_seconds = ttl_seconds
        self.lock_seconds = lock_seconds
        self.wait_seconds = wait_seconds
        self.fail_open = fail_open

    def get_or_compute(self, key: str, compute: Callable[[], Any]) -> tuple[Any, bool]:
        try:
            value = self.backend.cache_get(key)
            if value is not None:
                return value, True
            token = self.backend.acquire_lock(key, self.lock_seconds)
            if token is not None:
                try:
                    value = compute()
                    self.backend.cache_set(key, value, self.ttl_seconds)
                    return value, False
                finally:
                    self.backend.release_lock(key, token)
            deadline = time.monotonic() + self.wait_seconds
            while time.monotonic() < deadline:
                time.sleep(0.02)
                value = self.backend.cache_get(key)
                if value is not None:
                    return value, True
            raise TimeoutError(f"Cache stampede lock wait exceeded for {key}.")
        except CoordinationUnavailable:
            if not self.fail_open:
                raise
            return compute(), False

    def invalidate(self, prefix: str) -> int:
        try:
            return self.backend.cache_delete_prefix(prefix)
        except CoordinationUnavailable:
            if not self.fail_open:
                raise
            return 0
