from dataclasses import dataclass

import pytest

from app.rag_benchmark.models import (
    RAGBenchmarkModel,
)
from app.rag_benchmark.runner import (
    RAGBenchmarkRunner,
)
from app.rag_evaluation.models import (
    RAGEvaluationCase,
    RAGEvaluationDataset,
)


@dataclass
class FakeSummary:
    evaluated_cases: int
    failed_cases: int

    recall_at_k: float = 1.0
    precision_at_k: float = 0.9
    reciprocal_rank: float = 0.8

    answer_relevance: float = 0.75
    faithfulness: float = 0.85
    correctness: float = 0.9


@dataclass
class FakeEvaluationRun:
    summary_result: FakeSummary
    retrieval_strategy: str = "DenseRetrievalEngine"
    k: int = 5
    judge_provider: str = "ollama"
    judge_model: str = "qwen3:4b"

    failures: list[dict] = None
    results: list = None

    def __post_init__(self):
        if self.failures is None:
            self.failures = []

    def summary(self):
        return self.summary_result


class FakeEvaluationRunner:
    def __init__(self, model):
        self.model = model

    def run(self, dataset, generation_config=None):
        return FakeEvaluationRun(
            summary_result=FakeSummary(
                evaluated_cases=dataset.size,
                failed_cases=0,
            )
        )


def create_dataset():
    dataset = RAGEvaluationDataset(
        dataset_id="test-dataset",
        name="Test Dataset",
    )

    dataset.add_case(
        RAGEvaluationCase(
            case_id="case-1",
            question="What is the answer?",
            expected_answer="The answer is 42.",
            relevant_chunks=["chunk-1"],
        )
    )

    return dataset


def test_runner_requires_factory():
    with pytest.raises(ValueError):
        RAGBenchmarkRunner(None)


def test_runner_requires_callable_factory():
    with pytest.raises(TypeError):
        RAGBenchmarkRunner("invalid")


def test_runner_requires_dataset():
    runner = RAGBenchmarkRunner(
        lambda model: FakeEvaluationRunner(model)
    )

    with pytest.raises(TypeError):
        runner.run(
            dataset="invalid",
            models=[
                RAGBenchmarkModel(
                    provider="ollama",
                    model="qwen3:4b",
                )
            ],
        )


def test_runner_requires_model_list():
    runner = RAGBenchmarkRunner(
        lambda model: FakeEvaluationRunner(model)
    )

    with pytest.raises(TypeError):
        runner.run(
            dataset=create_dataset(),
            models="invalid",
        )


def test_runner_rejects_empty_models():
    runner = RAGBenchmarkRunner(
        lambda model: FakeEvaluationRunner(model)
    )

    with pytest.raises(ValueError):
        runner.run(
            dataset=create_dataset(),
            models=[],
        )


def test_runner_rejects_invalid_model():
    runner = RAGBenchmarkRunner(
        lambda model: FakeEvaluationRunner(model)
    )

    with pytest.raises(TypeError):
        runner.run(
            dataset=create_dataset(),
            models=["qwen3:4b"],
        )


def test_runner_benchmarks_multiple_models():
    created_models = []

    def factory(model):
        created_models.append(model)
        return FakeEvaluationRunner(model)

    runner = RAGBenchmarkRunner(factory)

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

    result = runner.run(
        dataset=create_dataset(),
        models=models,
    )

    assert result.total_models == 2
    assert len(result.results) == 2

    assert created_models == models

    assert result.results[0].model == "qwen3:4b"
    assert result.results[1].model == "llama3.2:3b"


def test_runner_maps_retrieval_metrics():
    runner = RAGBenchmarkRunner(
        lambda model: FakeEvaluationRunner(model)
    )

    result = runner.run(
        dataset=create_dataset(),
        models=[
            RAGBenchmarkModel(
                provider="ollama",
                model="qwen3:4b",
            )
        ],
    )

    model_result = result.results[0]

    assert (
        model_result.retrieval_metrics[
            "recall_at_k"
        ]
        == 1.0
    )

    assert (
        model_result.retrieval_metrics[
            "precision_at_k"
        ]
        == 0.9
    )

    assert (
        model_result.retrieval_metrics[
            "reciprocal_rank"
        ]
        == 0.8
    )


def test_runner_maps_generation_metrics():
    runner = RAGBenchmarkRunner(
        lambda model: FakeEvaluationRunner(model)
    )

    result = runner.run(
        dataset=create_dataset(),
        models=[
            RAGBenchmarkModel(
                provider="ollama",
                model="qwen3:4b",
            )
        ],
    )

    model_result = result.results[0]

    assert (
        model_result.generation_metrics[
            "answer_relevance"
        ]
        == 0.75
    )

    assert (
        model_result.generation_metrics[
            "faithfulness"
        ]
        == 0.85
    )

    assert (
        model_result.generation_metrics[
            "correctness"
        ]
        == 0.9
    )


def test_runner_preserves_evaluation_metadata():
    runner = RAGBenchmarkRunner(
        lambda model: FakeEvaluationRunner(model)
    )

    result = runner.run(
        dataset=create_dataset(),
        models=[
            RAGBenchmarkModel(
                provider="ollama",
                model="qwen3:4b",
            )
        ],
    )

    metadata = result.results[0].metadata

    assert (
        metadata["retrieval_strategy"]
        == "DenseRetrievalEngine"
    )

    assert metadata["k"] == 5
    assert metadata["judge_provider"] == "ollama"
    assert metadata["judge_model"] == "qwen3:4b"


def test_runner_handles_model_failure():
    def failing_factory(model):
        raise RuntimeError(
            f"Failed to initialize {model.model}"
        )

    runner = RAGBenchmarkRunner(
        failing_factory
    )

    dataset = create_dataset()

    result = runner.run(
        dataset=dataset,
        models=[
            RAGBenchmarkModel(
                provider="ollama",
                model="qwen3:4b",
            )
        ],
    )

    model_result = result.results[0]

    assert model_result.model == "qwen3:4b"
    assert model_result.evaluated_cases == 0
    assert model_result.failed_cases == 1
    assert len(model_result.failures) == 1
    assert "Failed to initialize" in (
        model_result.failures[0]["error"]
    )


def test_runner_handles_evaluation_failure():
    class FailingEvaluationRunner:
        def __init__(self, model):
            self.model = model

        def run(self, dataset, generation_config=None):
            raise RuntimeError(
                "Evaluation failed."
            )

    runner = RAGBenchmarkRunner(
        lambda model: FailingEvaluationRunner(model)
    )

    dataset = create_dataset()

    result = runner.run(
        dataset=dataset,
        models=[
            RAGBenchmarkModel(
                provider="ollama",
                model="qwen3:4b",
            )
        ],
    )

    model_result = result.results[0]

    assert model_result.evaluated_cases == 0
    assert model_result.failed_cases == 1
    assert "Evaluation failed." in (
        model_result.failures[0]["error"]
    )


def test_runner_uses_dataset_size_for_total_failures():
    class FailingEvaluationRunner:
        def __init__(self, model):
            self.model = model

        def run(self, dataset, generation_config=None):
            raise RuntimeError("failed")

    runner = RAGBenchmarkRunner(
        lambda model: FailingEvaluationRunner(model)
    )

    dataset = create_dataset()

    result = runner.run(
        dataset=dataset,
        models=[
            RAGBenchmarkModel(
                provider="ollama",
                model="qwen3:4b",
            )
        ],
    )

    assert result.results[0].failed_cases == dataset.size
    
def test_runner_passes_model_generation_config():
    captured = {}

    class CapturingEvaluationRunner:
        def run(self, dataset, generation_config=None):
            captured["config"] = generation_config

            return FakeEvaluationRun(
                summary_result=FakeSummary(
                    evaluated_cases=dataset.size,
                    failed_cases=0,
                )
            )

    runner = RAGBenchmarkRunner(
        lambda model: CapturingEvaluationRunner()
    )

    model = RAGBenchmarkModel(
        provider="ollama",
        model="llama3.2:3b",
    )

    runner.run(
        dataset=create_dataset(),
        models=[model],
    )

    config = captured["config"]

    assert config.provider == "ollama"
    assert config.model == "llama3.2:3b"
    assert config.temperature == 0.2
    assert config.max_tokens == 500
    assert config.think is False
    
def test_runner_maps_operational_metrics():
    class OperationalEvaluationRunner:
        def __init__(self, model):
            self.model = model

        def run(
            self,
            dataset,
            generation_config=None,
        ):
            from app.rag_evaluation.unified_models import (
                RAGUnifiedEvaluationRun,
            )

            raise NotImplementedError
        
def test_runner_maps_operational_metrics():
    class FakeEvaluationResult:
        def __init__(self, metrics):
            self.metadata = {
                "operational_metrics": metrics
            }

    class OperationalEvaluationRunner:
        def __init__(self, model):
            self.model = model

        def run(
            self,
            dataset,
            generation_config=None,
        ):
            return FakeEvaluationRun(
                summary_result=FakeSummary(
                    evaluated_cases=2,
                    failed_cases=0,
                ),
                results=[
                    FakeEvaluationResult(
                        {
                            "latency_ms": 1000.0,
                            "prompt_tokens": 100,
                            "completion_tokens": 20,
                            "tokens_per_second": 20.0,
                        }
                    ),
                    FakeEvaluationResult(
                        {
                            "latency_ms": 3000.0,
                            "prompt_tokens": 200,
                            "completion_tokens": 40,
                            "tokens_per_second": 20.0,
                        }
                    ),
                ],
            )

    runner = RAGBenchmarkRunner(
        lambda model: OperationalEvaluationRunner(model)
    )

    result = runner.run(
        dataset=create_dataset(),
        models=[
            RAGBenchmarkModel(
                provider="ollama",
                model="qwen3:4b",
            )
        ],
    )

    metrics = result.results[0].operational_metrics

    assert metrics["latency_ms"] == 2000.0
    assert metrics["prompt_tokens"] == 150.0
    assert metrics["completion_tokens"] == 30.0
    assert metrics["tokens_per_second"] == 20.0
    
def test_runner_persists_experiment(
    tmp_path,
):
    from app.tracking.local import (
        LocalExperimentTracker,
    )

    tracker = LocalExperimentTracker(
        str(tmp_path / "tracking.jsonl")
    )

    runner = RAGBenchmarkRunner(
        lambda model: FakeEvaluationRunner(model),
        experiment_tracker=tracker,
    )

    result = runner.run(
        dataset=create_dataset(),
        models=[
            RAGBenchmarkModel(
                provider="ollama",
                model="qwen3:4b",
            )
        ],
    )

    assert result.total_models == 1

    experiments = tracker.list_experiments(
        experiment_type="rag_benchmark"
    )

    assert len(experiments) == 1

    experiment = experiments[0]

    assert experiment.status == "success"
    assert experiment.dataset_id == "test-dataset"
    assert experiment.dataset_version == "1.0"

    assert experiment.parameters["model_count"] == 1
    assert experiment.parameters["case_count"] == 1
    assert experiment.parameters["models"] == [
        "ollama/qwen3:4b"
    ]

    assert experiment.metrics["recall_at_k"] == 1.0
    assert experiment.metrics["precision_at_k"] == 0.9
    assert experiment.metrics["reciprocal_rank"] == 0.8
    assert experiment.metrics["answer_relevance"] == 0.75
    assert experiment.metrics["faithfulness"] == 0.85
    assert experiment.metrics["correctness"] == 0.9
    
def test_runner_persists_experiment_across_tracker_reload(
    tmp_path,
):
    from app.tracking.local import (
        LocalExperimentTracker,
    )

    log_path = tmp_path / "tracking.jsonl"

    tracker = LocalExperimentTracker(
        str(log_path)
    )

    runner = RAGBenchmarkRunner(
        lambda model: FakeEvaluationRunner(model),
        experiment_tracker=tracker,
    )

    runner.run(
        dataset=create_dataset(),
        models=[
            RAGBenchmarkModel(
                provider="ollama",
                model="qwen3:4b",
            )
        ],
    )

    reloaded_tracker = LocalExperimentTracker(
        str(log_path)
    )

    experiments = reloaded_tracker.list_experiments(
        experiment_type="rag_benchmark"
    )

    assert len(experiments) == 1

    experiment = experiments[0]

    assert experiment.status == "success"
    assert experiment.dataset_id == "test-dataset"
    assert experiment.dataset_version == "1.0"

    assert experiment.parameters["model_count"] == 1
    assert experiment.parameters["case_count"] == 1

    assert experiment.metrics["recall_at_k"] == 1.0
    assert experiment.metrics["precision_at_k"] == 0.9
    assert experiment.metrics["correctness"] == 0.9