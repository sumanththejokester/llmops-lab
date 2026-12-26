# Phase 7 performance evidence

Evidence date: 2026-12-26. This report contains only measurements executed in
this checkout. It does not promote illustrative routing metadata to benchmark
evidence and does not claim a production SLA.

## Reproduction

```powershell
$env:PYTHONPATH = (Get-Location).Path
& .\.venv\Scripts\python.exe scripts\benchmark_retrieval_local.py --documents 500 --repetitions 200
```

Workload: `synthetic-phase7-retrieval-v1`, 500 synthetic chunks, top-k 5, 200
observations per method, no warmup, monotonic nanosecond clock converted to
milliseconds. Hardware and OS: Windows 11, Intel i5-10300H, 16 GB RAM, GTX
1650 4 GB. Python: 3.14.3 in `.venv`. Retrieval benchmark excludes generation,
network calls, Qdrant I/O and reranking.

| Method | Index/init ms | Median ms | p95 ms | p99 ms |
|---|---:|---:|---:|---:|
| BM25 in-memory | 6.113 | 1.801 | 3.706 | 10.982 |
| Dense cosine in-memory | 6.113 shared setup | 1.300 | 2.630 | 5.234 |

## Findings

- The measured workload is dominated by Python in-memory scans and sorting;
  no optimization was applied because this is a small synthetic corpus and no
  correctness-preserving bottleneck requiring a change was demonstrated.
- Qdrant HNSW, exact-vs-ANN recall, reranking, cache hit rate, PostgreSQL query
  plans, concurrency/load, cold model startup and GPU-vs-CPU inference remain
  unverified in this batch. They remain explicit limitations.
- The benchmark implementation is [benchmark_retrieval_local.py](./scripts/benchmark_retrieval_local.py)
  and can be rerun without hosted inference or paid services.
