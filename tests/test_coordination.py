import threading
import time
import multiprocessing

import pytest
from unittest.mock import Mock

from app.core.coordination import (
    CacheCoordinator,
    CoordinationPermit,
    CoordinationUnavailable,
    LocalCoordinationBackend,
    RedisCoordinationBackend,
)
from app.rag.embeddings.cached import CachingEmbeddingProvider
from app.rag.models import DocumentChunk
from app.rag.reranking.models import RerankedChunk, RerankingResult
from app.rag.service import RAGService


class FakeEmbeddingProvider:
    model_name = "fake-embedding"
    version = "v2"
    dimensions = 2

    def __init__(self):
        self.calls = 0

    def embed(self, text):
        self.calls += 1
        return [float(len(text)), 1.0]

    def embed_batch(self, texts):
        self.calls += 1
        return [[float(len(text)), 1.0] for text in texts]


def test_local_coordination_rate_permit_cooldown_and_cache():
    backend = LocalCoordinationBackend()
    backend.acquire_rate_slot("test", 1, 10, 0.01)
    with pytest.raises(TimeoutError):
        backend.acquire_rate_slot("test", 1, 10, 0.01)

    permit = backend.acquire_permit("test", 1, 1, 0.01)
    with pytest.raises(TimeoutError):
        backend.acquire_permit("test", 1, 1, 0.01)
    assert permit.release() is True

    backend.set_cooldown("ollama", 0.05, "test")
    assert backend.cooldown_remaining("ollama") > 0
    time.sleep(0.06)
    assert backend.cooldown_remaining("ollama") == 0

    cache = CacheCoordinator(backend, ttl_seconds=10, lock_seconds=1, wait_seconds=1, fail_open=False)
    value, hit = cache.get_or_compute("cache-key", lambda: {"value": 1})
    assert value == {"value": 1} and hit is False
    value, hit = cache.get_or_compute("cache-key", lambda: {"value": 2})
    assert value == {"value": 1} and hit is True


def test_local_cache_stampede_has_one_owner():
    backend = LocalCoordinationBackend()
    cache = CacheCoordinator(backend, ttl_seconds=10, lock_seconds=1, wait_seconds=2, fail_open=False)
    calls = 0
    calls_lock = threading.Lock()
    barrier = threading.Barrier(2)
    results = []

    def compute():
        nonlocal calls
        with calls_lock:
            calls += 1
        time.sleep(0.1)
        return "computed"

    def worker():
        barrier.wait()
        results.append(cache.get_or_compute("stampede", compute)[0])

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert results == ["computed", "computed"]
    assert calls == 1


def test_embedding_cache_uses_model_version_and_content_key():
    backend = LocalCoordinationBackend()
    provider = FakeEmbeddingProvider()
    cached = CachingEmbeddingProvider(provider, backend, 10, 1, 1, False)

    assert cached.embed("alpha") == [5.0, 1.0]
    assert cached.embed("alpha") == [5.0, 1.0]
    assert cached.embed("beta") == [4.0, 1.0]
    assert provider.calls == 2


def test_retrieval_cache_is_document_scoped_and_invalidatable():
    backend = LocalCoordinationBackend()
    chunk = DocumentChunk("chunk-1", "doc-1", "cached content", 0)
    pipeline = Mock()
    pipeline.run.return_value = RerankingResult(
        query="question",
        chunks=[RerankedChunk(chunk, 0.9, 1)],
        metadata={"retrieval_strategy": "test"},
    )
    service = RAGService(
        chunker=Mock(),
        embedding_provider=Mock(),
        vector_store=Mock(),
        retrieval_pipeline=pipeline,
        reranker=Mock(),
        context_builder=Mock(),
        citation_builder=Mock(),
        prompt_builder=Mock(),
        generation_service=Mock(),
        coordination_backend=backend,
    )
    service._prepared_document_id = "doc-1"

    assert service._retrieve_context("question").chunks[0].chunk.chunk_id == "chunk-1"
    assert service._retrieve_context("question").chunks[0].chunk.chunk_id == "chunk-1"
    assert pipeline.run.call_count == 1
    assert service.retrieval_cache.invalidate("retrieval:doc-1:") == 1
    service._retrieve_context("question")
    assert pipeline.run.call_count == 2


@pytest.mark.integration
def test_redis_atomic_rate_limit_and_owner_safe_permits():
    backend = RedisCoordinationBackend(
        "redis://127.0.0.1:6379/0",
        1.0,
        f"llmops-test-{time.time_ns()}",
    )
    assert backend.health() is True
    peer = RedisCoordinationBackend("redis://127.0.0.1:6379/0", 1.0, backend.namespace)
    backend.set_cooldown("shared-provider", 1, "test")
    assert peer.cooldown_remaining("shared-provider") > 0
    backend.acquire_rate_slot("shared", 2, 10, 0.1)
    peer.acquire_rate_slot("shared", 2, 10, 0.1)
    with pytest.raises(TimeoutError):
        backend.acquire_rate_slot("shared", 2, 10, 0.05)

    permit = backend.acquire_permit("shared", 1, 1, 0.1)
    foreign = CoordinationPermit(backend, permit.key, "foreign-token", 1)
    assert backend.release_permit(foreign) is False
    assert permit.release() is True


def _permit_process_worker(url, namespace, result_queue, release_event, hold):
    backend = RedisCoordinationBackend(url, 1.0, namespace)
    try:
        permit = backend.acquire_permit("process", 1, 120, 0.5)
        result_queue.put("acquired")
        if hold:
            release_event.wait(60)
        permit.release()
    except Exception as exc:
        result_queue.put(type(exc).__name__)


@pytest.mark.integration
def test_redis_permit_is_shared_across_independent_processes():
    namespace = f"llmops-test-{time.time_ns()}"
    context = multiprocessing.get_context("spawn")
    queue = context.Queue()
    release_event = context.Event()
    first = context.Process(
        target=_permit_process_worker,
        args=("redis://127.0.0.1:6379/0", namespace, queue, release_event, True),
    )
    second = context.Process(
        target=_permit_process_worker,
        args=("redis://127.0.0.1:6379/0", namespace, queue, release_event, False),
    )
    try:
        first.start()
        assert queue.get(timeout=30) == "acquired"
        second.start()
        assert queue.get(timeout=30) == "TimeoutError"
    finally:
        release_event.set()
        first.join(timeout=5)
        if second.pid is not None:
            second.join(timeout=5)
        if first.is_alive():
            first.terminate()
            first.join(timeout=5)
        if second.is_alive():
            second.terminate()
            second.join(timeout=5)
    assert first.exitcode == 0
    assert second.exitcode == 0


@pytest.mark.integration
def test_redis_lease_expiry_cache_stampede_and_invalidation():
    backend = RedisCoordinationBackend(
        "redis://127.0.0.1:6379/0",
        1.0,
        f"llmops-test-{time.time_ns()}",
    )
    permit = backend.acquire_permit("lease", 1, 0.1, 0.1)
    time.sleep(0.15)
    recovered = backend.acquire_permit("lease", 1, 1, 0.1)
    recovered.release()
    permit.release()

    cache = CacheCoordinator(backend, ttl_seconds=10, lock_seconds=1, wait_seconds=2, fail_open=False)
    calls = 0
    lock = threading.Lock()
    barrier = threading.Barrier(2)

    def compute():
        nonlocal calls
        with lock:
            calls += 1
        time.sleep(0.1)
        return {"document_id": "doc-1", "value": calls}

    results = []

    def worker():
        barrier.wait()
        results.append(cache.get_or_compute("retrieval:doc-1:key", compute)[0])

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert results == [{"document_id": "doc-1", "value": 1}] * 2
    assert calls == 1
    assert cache.get_or_compute("retrieval:doc-1:key", compute)[0]["value"] == 1
    assert cache.invalidate("retrieval:doc-1:") == 1
    assert cache.get_or_compute("retrieval:doc-1:key", compute)[0]["value"] == 2


@pytest.mark.integration
def test_redis_failure_is_fail_closed_for_coordination_and_explicit_for_cache():
    backend = RedisCoordinationBackend(
        "redis://127.0.0.1:6399/0",
        0.1,
        f"llmops-test-{time.time_ns()}",
    )
    with pytest.raises(CoordinationUnavailable):
        backend.acquire_rate_slot("shared", 1, 10, 0.1)

    cache = CacheCoordinator(backend, ttl_seconds=10, lock_seconds=1, wait_seconds=1, fail_open=True)
    assert cache.get_or_compute("cache", lambda: "computed") == ("computed", False)
    strict = CacheCoordinator(backend, ttl_seconds=10, lock_seconds=1, wait_seconds=1, fail_open=False)
    with pytest.raises(CoordinationUnavailable):
        strict.get_or_compute("cache", lambda: "not-computed")
