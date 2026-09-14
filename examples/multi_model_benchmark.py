from app.benchmark.models import BenchmarkModel
from app.benchmark.runner import BenchmarkRunner
from app.datasets.dataset import Dataset
from app.datasets.models import DatasetExample
from app.evaluation.deterministic import (
    ContainsEvaluator,
    ExactMatchEvaluator,
    NormalizedExactMatchEvaluator,
    TokenF1Evaluator,
)
from app.evaluation.pipeline import EvaluationPipeline
from app.evaluation.runner import EvaluationRunner
from app.models.gateway import ModelGateway
from app.tracking.local import LocalExperimentTracker


def build_dataset() -> Dataset:
    return Dataset(
        name="multi-model-smoke",
        version="1.0.0",
        examples=[
            DatasetExample(
                input="What is the capital of France?",
                expected_output="Paris",
                metadata={"case_id": "capital-france"},
            ),
            DatasetExample(
                input="What is 2 + 2?",
                expected_output="4",
                metadata={"case_id": "simple-math"},
            ),
            DatasetExample(
                input="What color is the sky on a clear day?",
                expected_output="blue",
                metadata={"case_id": "sky-color"},
            ),
        ],
    )


def build_pipeline() -> EvaluationPipeline:
    gateway = ModelGateway()

    evaluation_runner = EvaluationRunner(
        evaluators=[
            ExactMatchEvaluator(),
            NormalizedExactMatchEvaluator(),
            ContainsEvaluator(),
            TokenF1Evaluator(),
        ]
    )

    return EvaluationPipeline(
        gateway=gateway,
        runner=evaluation_runner,
    )


def main() -> None:
    dataset = build_dataset()
    pipeline = build_pipeline()

    tracker = LocalExperimentTracker(
        log_path="data/runs/multi_model_benchmark.jsonl"
    )

    runner = BenchmarkRunner(
        pipeline=pipeline,
        experiment_tracker=tracker,
    )

    models = [
        BenchmarkModel(
            model="qwen3:4b",
            provider="ollama",
            generation_kwargs={
                "temperature": 0.0,
                "num_predict": 64,
                "think": False,
            },
        ),
        BenchmarkModel(
            model="llama3.2:3b",
            provider="ollama",
            generation_kwargs={
                "temperature": 0.0,
                "num_predict": 64,
            },
        ),
    ]

    benchmark = runner.run(
        dataset=dataset,
        models=models,
        threshold=0.5,
    )

    print()
    print("=== MULTI-MODEL BENCHMARK ===")
    print(f"Benchmark ID: {benchmark.benchmark_id}")
    print(f"Dataset: {dataset.name} v{dataset.version}")
    print(f"Total results: {benchmark.total_cases}")
    print()

    for result in benchmark.results:
        print(
            f"{result.model:15} | "
            f"{result.case_id:20} | "
            f"score={result.evaluation_score:.3f} | "
            f"passed={result.passed} | "
            f"latency={result.latency_ms:.0f} ms"
        )
        
    print()
    print("=== MODEL SUMMARY ===")

    for model, metrics in benchmark.model_summary.items():
        print(
            f"{model:15} | "
            f"cases={int(metrics['case_count'])} | "
            f"score={metrics['average_score']:.3f} | "
            f"pass_rate={metrics['pass_rate']:.2%} | "
            f"latency={metrics['average_latency_ms']:.0f} ms | "
            f"tokens/sec={metrics['average_tokens_per_second']:.2f}"
        )


if __name__ == "__main__":
    main()