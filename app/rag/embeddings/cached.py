from __future__ import annotations

import hashlib

from app.core.coordination import CacheCoordinator, CoordinationBackend, CoordinationUnavailable
from app.rag.embeddings.provider import EmbeddingProvider


class CachingEmbeddingProvider(EmbeddingProvider):
    """Embedding provider wrapper with versioned, content-addressed caching."""

    def __init__(self, provider: EmbeddingProvider, backend: CoordinationBackend, ttl_seconds: int, lock_seconds: float, wait_seconds: float, fail_open: bool):
        self.provider = provider
        self.cache = CacheCoordinator(
            backend,
            ttl_seconds=ttl_seconds,
            lock_seconds=lock_seconds,
            wait_seconds=wait_seconds,
            fail_open=fail_open,
        )

    @property
    def model_name(self) -> str:
        return self.provider.model_name

    @property
    def version(self) -> str:
        return getattr(self.provider, "version", "v1")

    @property
    def dimensions(self) -> int:
        return self.provider.dimensions

    def _key(self, text: str) -> str:
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        return f"embedding:{self.model_name}:{self.version}:{self.dimensions}:{digest}"

    def embed(self, text: str) -> list[float]:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("text must be a non-empty string.")
        value, _ = self.cache.get_or_compute(self._key(text), lambda: self.provider.embed(text))
        return [float(item) for item in value]

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            raise ValueError("texts cannot be empty.")
        results: list[list[float] | None] = [None] * len(texts)
        missing: list[tuple[int, str]] = []
        for index, text in enumerate(texts):
            if not isinstance(text, str) or not text.strip():
                raise ValueError("texts must contain only non-empty strings.")
            try:
                value = self.cache.backend.cache_get(self._key(text))
            except CoordinationUnavailable:
                if not self.cache.fail_open:
                    raise
                computed = self.provider.embed_batch(texts)
                return [[float(item) for item in embedding] for embedding in computed]
            if value is None:
                missing.append((index, text))
            else:
                results[index] = [float(item) for item in value]
        if missing:
            computed = self.provider.embed_batch([text for _, text in missing])
            if len(computed) != len(missing):
                raise ValueError("embedding count does not match input count.")
            for (index, text), embedding in zip(missing, computed):
                results[index] = [float(item) for item in embedding]
                try:
                    self.cache.backend.cache_set(self._key(text), results[index], self.cache.ttl_seconds)
                except Exception:
                    if not self.cache.fail_open:
                        raise
        return [item for item in results if item is not None]
