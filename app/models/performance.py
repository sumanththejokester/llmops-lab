"""Measured model profiles that can safely feed routing."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PerformanceProfile:
    provider: str
    model: str
    dataset_id: str
    dataset_version: str
    dataset_hash: str
    evaluation_signature: str
    case_count: int
    success_count: int
    quality_score: float | None
    latency_ms: float | None
    source: str = "benchmark"

    def __post_init__(self):
        if self.case_count <= 0:
            raise ValueError("case_count must be positive.")
        if not 0 <= self.success_count <= self.case_count:
            raise ValueError("success_count must be within case_count.")
        if not self.dataset_hash:
            raise ValueError("dataset_hash is required.")

    def to_metadata(self) -> dict[str, Any]:
        metadata: dict[str, Any] = {
            "profile_source": self.source,
            "profile_dataset_id": self.dataset_id,
            "profile_dataset_version": self.dataset_version,
            "profile_dataset_hash": self.dataset_hash,
            "profile_evaluation_signature": self.evaluation_signature,
            "profile_case_count": self.case_count,
            "profile_success_count": self.success_count,
        }
        if self.quality_score is not None:
            metadata["quality_score"] = self.quality_score
        if self.latency_ms is not None:
            metadata["expected_latency_ms"] = self.latency_ms
        return metadata


def profiles_from_benchmark(
    benchmark,
    *,
    dataset_id: str,
    dataset_version: str,
    dataset_hash: str,
    evaluation_signature: str,
) -> list[PerformanceProfile]:
    """Convert a benchmark into measured profiles without comparing runs."""
    if benchmark.metadata.get("dataset_id") != dataset_id:
        raise ValueError("Benchmark dataset_id does not match the requested profile.")
    if benchmark.metadata.get("dataset_version") != dataset_version:
        raise ValueError("Benchmark dataset_version does not match the requested profile.")
    if benchmark.metadata.get("dataset_hash") != dataset_hash:
        raise ValueError("Benchmark dataset_hash does not match the requested profile.")

    grouped: dict[tuple[str, str], list[Any]] = {}
    for result in benchmark.results:
        grouped.setdefault((result.provider, result.model), []).append(result)

    profiles = []
    for (provider, model), results in grouped.items():
        completed = [result for result in results if result.status == "completed"]
        latencies = [
            result.latency_ms for result in completed
            if result.latency_ms is not None
        ]
        profiles.append(
            PerformanceProfile(
                provider=provider,
                model=model,
                dataset_id=dataset_id,
                dataset_version=dataset_version,
                dataset_hash=dataset_hash,
                evaluation_signature=evaluation_signature,
                case_count=len(results),
                success_count=sum(1 for result in completed if result.passed),
                quality_score=(
                    sum(result.evaluation_score for result in completed) / len(completed)
                    if completed else None
                ),
                latency_ms=(sum(latencies) / len(latencies) if latencies else None),
            )
        )
    return profiles
