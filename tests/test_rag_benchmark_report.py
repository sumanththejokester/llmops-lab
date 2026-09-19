from app.rag_benchmark.models import (
    RAGBenchmarkModelResult,
    RAGBenchmarkRun,
)
from app.rag_benchmark.report import (
    format_benchmark_report,
)


def test_format_benchmark_report():
    benchmark_run = RAGBenchmarkRun(
        benchmark_id="benchmark-1",
        dataset_id="dataset-1",
    )

    benchmark_run.add_result(
        RAGBenchmarkModelResult(
            provider="ollama",
            model="qwen3:4b",
            retrieval_metrics={
                "recall_at_k": 1.0,
                "precision_at_k": 0.8,
                "reciprocal_rank": 1.0,
            },
            generation_metrics={
                "answer_relevance": 0.75,
                "faithfulness": 1.0,
                "correctness": 0.9,
            },
            evaluated_cases=1,
            failed_cases=0,
        )
    )

    report = format_benchmark_report(
        benchmark_run
    )

    assert "RAG MULTI-MODEL BENCHMARK" in report
    assert "qwen3:4b" in report
    assert "Recall@5:       1.00" in report
    assert "Precision@5:    0.80" in report
    assert "Relevance:      0.75" in report
    assert "Faithfulness:   1.00" in report
    assert "Correctness:    0.90" in report