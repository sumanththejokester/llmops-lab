import pytest

from app.rag_benchmark.dataset import (
    build_company_policy_benchmark_dataset,
)
from app.rag_benchmark.factory import (
    RAGBenchmarkEvaluationFactory,
)
from app.rag_benchmark.models import (
    RAGBenchmarkModel,
)
from app.rag_benchmark.pipeline import (
    build_rag_benchmark_pipeline,
)
from app.rag_benchmark.runner import (
    RAGBenchmarkRunner,
)
from app.rag_benchmark.report import (
    format_benchmark_report,
)


@pytest.mark.integration
def test_real_multi_model_rag_benchmark():
    document, chunks, dataset = (
        build_company_policy_benchmark_dataset()
    )

    pipeline = build_rag_benchmark_pipeline(
        chunks=chunks,
    )

    factory = RAGBenchmarkEvaluationFactory(
        pipeline=pipeline,
    )

    benchmark_runner = RAGBenchmarkRunner(
        factory.create,
    )

    models = [
        RAGBenchmarkModel(
            provider="ollama",
            model="qwen3:4b",
        ),
        RAGBenchmarkModel(
            provider="ollama",
            model="llama3.2:3b",
        ),
    ]

    benchmark_run = benchmark_runner.run(
        dataset=dataset,
        models=models,
    )
    
    print(
        format_benchmark_report(
            benchmark_run
        )
    )

    assert benchmark_run.total_models == 2
    assert len(benchmark_run.results) == 2

    for result in benchmark_run.results:
        assert result.provider == "ollama"
        assert result.model in {
            "qwen3:4b",
            "llama3.2:3b",
        }

        assert result.total_cases == dataset.size

        assert result.evaluated_cases + (
            result.failed_cases
        ) == dataset.size