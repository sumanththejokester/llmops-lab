from app.benchmark.models import BenchmarkModel
from app.benchmark.runner import BenchmarkRunner
from app.datasets.dataset import Dataset
from app.datasets.models import DatasetExample
from app.evaluation.deterministic import ExactMatchEvaluator
from app.evaluation.pipeline import EvaluationPipeline
from app.evaluation.runner import EvaluationRunner
from app.models.gateway import GatewayResult, ModelGateway
from app.models.result import GenerationResult
from app.tracking.local import LocalExperimentTracker


def test_benchmark_creates_tracking_experiment(
    tmp_path,
    monkeypatch,
):
    dataset = Dataset(
        name="tracking-dataset",
        version="1.0.0",
    )

    dataset.add_example(
        DatasetExample(
            input="What is 2 + 2?",
            expected_output="4",
        )
    )

    evaluation_runner = EvaluationRunner(
        evaluators=[
            ExactMatchEvaluator(),
        ]
    )

    pipeline = EvaluationPipeline(
        gateway=ModelGateway(),
        runner=evaluation_runner,
    )

    tracker = LocalExperimentTracker(
        str(tmp_path / "tracking.jsonl")
    )

    benchmark_runner = BenchmarkRunner(
        pipeline=pipeline,
        benchmark_logger=None,
        experiment_tracker=tracker,
    )

    def fake_generate_with_context(*args, **kwargs):
        generation = GenerationResult(
            text="4",
            model=kwargs.get("model", "test-model"),
            provider=kwargs.get("provider", "ollama"),
            latency_ms=10.0,
            prompt_tokens=5,
            completion_tokens=1,
            eval_duration_ms=100.0,
        )

        return GatewayResult(
            generation=generation,
            run_id="test-run-id",
            trace_id="test-trace-id",
        )

    monkeypatch.setattr(
        pipeline.gateway,
        "generate_with_context",
        fake_generate_with_context,
    )

    benchmark = benchmark_runner.run(
        dataset=dataset,
        models=[
            BenchmarkModel(
                model="test-model",
                provider="ollama",
            )
        ],
        threshold=1.0,
    )

    assert benchmark.total_cases == 1

    assert len(tracker._experiments) == 1

    experiment = next(
        iter(tracker._experiments.values())
    )

    assert experiment.experiment_type == "benchmark"
    assert experiment.model == "test-model"
    assert experiment.provider == "ollama"
    assert experiment.dataset_id == "tracking-dataset"
    assert experiment.dataset_version == "1.0.0"
    assert experiment.status == "success"
    assert experiment.metrics["average_score"] == 1.0