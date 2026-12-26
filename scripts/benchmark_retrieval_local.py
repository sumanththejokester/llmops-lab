"""Reproducible, inference-free retrieval benchmark for Phase 7.

The workload is synthetic and intentionally measures retrieval/indexing only;
it must not be used as a generation or production SLA claim.
"""
from __future__ import annotations

import argparse
import json
import platform
import statistics
import sys
from time import perf_counter_ns

from app.rag.models import DocumentChunk
from app.rag.retrieval.bm25 import BM25RetrievalEngine
from app.rag.retrieval.models import RetrievalConfig
from app.rag.vectorstore.in_memory import InMemoryVectorStore
from app.rag.vectorstore.models import VectorRecord


def percentile(values: list[float], p: float) -> float:
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, round((len(ordered) - 1) * p)))
    return ordered[index]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--documents", type=int, default=500)
    parser.add_argument("--repetitions", type=int, default=200)
    args = parser.parse_args()
    chunks = [DocumentChunk(f"c-{i}", f"d-{i}", f"tenant-safe retrieval document {i} service reliability", i) for i in range(args.documents)]
    query = "service reliability"
    config = RetrievalConfig(top_k=5)
    index_start = perf_counter_ns()
    bm25 = BM25RetrievalEngine(chunks)
    dense = InMemoryVectorStore()
    dense.add([VectorRecord(chunk.chunk_id, chunk, [1.0, float(i % 7) + 1.0]) for i, chunk in enumerate(chunks)])
    index_ms = (perf_counter_ns() - index_start) / 1_000_000
    timings: dict[str, list[float]] = {"bm25_ms": [], "dense_ms": []}
    for _ in range(args.repetitions):
        started = perf_counter_ns(); bm25.retrieve(query, config); timings["bm25_ms"].append((perf_counter_ns() - started) / 1_000_000)
        started = perf_counter_ns(); dense.search([1.0, 2.0], top_k=5); timings["dense_ms"].append((perf_counter_ns() - started) / 1_000_000)
    result = {"environment": {"os": platform.platform(), "python": sys.version.split()[0]}, "workload": {"documents": args.documents, "repetitions": args.repetitions, "top_k": 5, "warmup": 0, "dataset": "synthetic-phase7-retrieval-v1"}, "index_ms": round(index_ms, 3), "methods": {name: {"median_ms": round(statistics.median(values), 3), "p95_ms": round(percentile(values, .95), 3), "p99_ms": round(percentile(values, .99), 3)} for name, values in timings.items()}}
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
