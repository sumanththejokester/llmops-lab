import pytest

from app.rag_benchmark.models import (
    RAGBenchmarkModel,
    RAGBenchmarkModelResult,
    RAGBenchmarkRun,
    RAGBenchmarkSummary,
)


def test_benchmark_model_creation() -> None:
    model = RAGBenchmarkModel(
        provider="ollama",
        model="qwen3:4b",
    )

    assert model.provider == "ollama"
    assert model.model == "qwen3:4b"
    assert model.display_name == "qwen3:4b"


def test_benchmark_model_custom_name() -> None:
    model = RAGBenchmarkModel(
        provider="ollama",
        model="qwen3:4b",
        name="Qwen 3 4B",
    )

    assert model.display_name == "Qwen 3 4B"


def test_benchmark_model_rejects_empty_provider() -> None:
    with pytest.raises(ValueError):
        RAGBenchmarkModel(
            provider="",
            model="qwen3:4b",
        )


def test_benchmark_model_rejects_empty_model() -> None:
    with pytest.raises(ValueError):
        RAGBenchmarkModel(
            provider="ollama",
            model="",
        )


def test_benchmark_model_to_dict() -> None:
    model = RAGBenchmarkModel(
        provider="ollama",
        model="qwen3:4b",
        name="Qwen 3 4B",
    )

    data = model.to_dict()

    assert data["provider"] == "ollama"
    assert data["model"] == "qwen3:4b"
    assert data["display_name"] == "Qwen 3 4B"


def test_benchmark_model_result_creation() -> None:
    result = RAGBenchmarkModelResult(
        provider="ollama",
        model="qwen3:4b",
        retrieval_metrics={
            "recall_at_k": 1.0,
            "precision_at_k": 1.0,
            "reciprocal_rank": 1.0,
        },
        generation_metrics={
            "answer_relevance": 0.75,
            "faithfulness": 1.0,
            "correctness": 1.0,
        },
        operational_metrics={
            "average_latency_ms": 5000.0,
            "average_tokens_per_second": 15.0,
        },
        evaluated_cases=10,
        failed_cases=1,
    )

    assert result.total_cases == 11
    assert result.evaluated_cases == 10
    assert result.failed_cases == 1


def test_benchmark_model_result_rejects_negative_cases() -> None:
    with pytest.raises(ValueError):
        RAGBenchmarkModelResult(
            provider="ollama",
            model="qwen3:4b",
            evaluated_cases=-1,
        )


def test_benchmark_model_result_rejects_non_numeric_metric() -> None:
    with pytest.raises(TypeError):
        RAGBenchmarkModelResult(
            provider="ollama",
            model="qwen3:4b",
            retrieval_metrics={
                "recall_at_k": "bad",
            },
        )


def test_benchmark_model_result_to_dict() -> None:
    result = RAGBenchmarkModelResult(
        provider="ollama",
        model="qwen3:4b",
        retrieval_metrics={
            "recall_at_k": 1.0,
        },
        evaluated_cases=5,
    )

    data = result.to_dict()

    assert data["model"] == "qwen3:4b"
    assert data["total_cases"] == 5
    assert data["retrieval_metrics"]["recall_at_k"] == 1.0


def test_benchmark_run_creation() -> None:
    run = RAGBenchmarkRun(
        benchmark_id="benchmark-001",
        dataset_id="dataset-001",
    )

    assert run.benchmark_id == "benchmark-001"
    assert run.dataset_id == "dataset-001"
    assert run.total_models == 0


def test_benchmark_run_add_result() -> None:
    run = RAGBenchmarkRun(
        benchmark_id="benchmark-001",
        dataset_id="dataset-001",
    )

    result = RAGBenchmarkModelResult(
        provider="ollama",
        model="qwen3:4b",
        evaluated_cases=5,
    )

    run.add_result(result)

    assert run.total_models == 1
    assert run.results[0] is result


def test_benchmark_run_rejects_invalid_result() -> None:
    run = RAGBenchmarkRun(
        benchmark_id="benchmark-001",
        dataset_id="dataset-001",
    )

    with pytest.raises(TypeError):
        run.add_result("invalid")  # type: ignore[arg-type]


def test_benchmark_run_summary() -> None:
    run = RAGBenchmarkRun(
        benchmark_id="benchmark-001",
        dataset_id="dataset-001",
    )

    run.add_result(
        RAGBenchmarkModelResult(
            provider="ollama",
            model="qwen3:4b",
            evaluated_cases=5,
        )
    )

    run.add_result(
        RAGBenchmarkModelResult(
            provider="ollama",
            model="llama3.2:3b",
            evaluated_cases=5,
        )
    )

    summary = run.summary()

    assert isinstance(summary, RAGBenchmarkSummary)
    assert summary.total_models == 2
    assert summary.total_cases == 5
    assert len(summary.model_results) == 2


def test_benchmark_run_rejects_empty_id() -> None:
    with pytest.raises(ValueError):
        RAGBenchmarkRun(
            benchmark_id="",
            dataset_id="dataset-001",
        )


def test_benchmark_summary_to_dict() -> None:
    result = RAGBenchmarkModelResult(
        provider="ollama",
        model="qwen3:4b",
        evaluated_cases=5,
    )

    summary = RAGBenchmarkSummary(
        total_models=1,
        total_cases=5,
        model_results=[result],
    )

    data = summary.to_dict()

    assert data["total_models"] == 1
    assert data["total_cases"] == 5
    assert len(data["model_results"]) == 1