from types import SimpleNamespace

import pytest

from app.models.catalog import build_model_catalog
from app.models.performance import profiles_from_benchmark


def test_benchmark_profile_updates_only_matching_catalog_route():
    benchmark = SimpleNamespace(
        metadata={
            "dataset_id": "demo",
            "dataset_version": "1",
            "dataset_hash": "hash",
        },
        results=[
            SimpleNamespace(
                provider="ollama", model="qwen3:4b", status="completed",
                passed=True, evaluation_score=0.9, latency_ms=100.0,
            ),
        ],
    )
    profiles = profiles_from_benchmark(
        benchmark,
        dataset_id="demo",
        dataset_version="1",
        dataset_hash="hash",
        evaluation_signature="exact-match:v1",
    )
    catalog = build_model_catalog().with_performance_profiles(profiles)
    route = catalog.to_registry().get("qwen3:4b", "ollama")

    assert route.metadata["profile_source"] == "benchmark"
    assert route.metadata["quality_score"] == 0.9
    assert route.metadata["expected_latency_ms"] == 100.0


def test_profile_rejects_incompatible_dataset():
    benchmark = SimpleNamespace(
        metadata={"dataset_id": "other", "dataset_version": "1", "dataset_hash": "hash"},
        results=[],
    )

    with pytest.raises(ValueError, match="dataset_id"):
        profiles_from_benchmark(
            benchmark,
            dataset_id="demo",
            dataset_version="1",
            dataset_hash="hash",
            evaluation_signature="v1",
        )
