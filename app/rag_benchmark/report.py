from __future__ import annotations

from app.rag_benchmark.models import (
    RAGBenchmarkRun,
)


def format_benchmark_report(
    benchmark_run: RAGBenchmarkRun,
) -> str:
    lines = [
        "=" * 60,
        "             RAG MULTI-MODEL BENCHMARK",
        "=" * 60,
        "",
        f"Benchmark ID: {benchmark_run.benchmark_id}",
        f"Dataset: {benchmark_run.dataset_id}",
        f"Models: {benchmark_run.total_models}",
        "",
    ]

    for result in benchmark_run.results:
        lines.extend(
            [
                "-" * 60,
                f"Model: {result.model}",
                f"Provider: {result.provider}",
                "-" * 60,
                "",
                "Retrieval",
                (
                    "  Recall@{}:       ".format(
                        result.metadata.get("k", 5)
                    )
                    + f"{result.retrieval_metrics.get('recall_at_k', 0.0):.2f}"
                ),
                (
                    "  Precision@{}:    ".format(
                        result.metadata.get("k", 5)
                    )
                    + f"{result.retrieval_metrics.get('precision_at_k', 0.0):.2f}"
                ),
                (
                    "  MRR:            "
                    f"{result.retrieval_metrics.get('reciprocal_rank', 0.0):.2f}"
                ),
                "",
                "Generation",
                (
                    "  Relevance:      "
                    f"{result.generation_metrics.get('answer_relevance', 0.0):.2f}"
                ),
                (
                    "  Faithfulness:   "
                    f"{result.generation_metrics.get('faithfulness', 0.0):.2f}"
                ),
                (
                    "  Correctness:    "
                    f"{result.generation_metrics.get('correctness', 0.0):.2f}"
                ),
                "",
                "Cases",
                f"  Evaluated:      {result.evaluated_cases}",
                f"  Failed:         {result.failed_cases}",
                "",
            ]
        )
        
        lines.extend([
            "Operational",
            f"  Latency:           {result.operational_metrics.get('latency_ms', 0.0):.2f} ms",
            f"  Prompt Tokens:     {result.operational_metrics.get('prompt_tokens', 0.0):.2f}",
            f"  Completion Tokens: {result.operational_metrics.get('completion_tokens', 0.0):.2f}",
            f"  Total Tokens:      {result.operational_metrics.get('total_tokens', 0.0):.2f}",
            f"  Tokens/sec:        {result.operational_metrics.get('tokens_per_second', 0.0):.2f}",
        ])

    lines.append("=" * 60)

    return "\n".join(lines)