from app.benchmark.models import BenchmarkModel
from app.benchmark.runner import BenchmarkRunner
from app.datasets.dataset import Dataset
from app.datasets.models import DatasetExample
from app.evaluation.deterministic import ExactMatchEvaluator
from app.evaluation.runner import EvaluationRunner
from app.evaluation.pipeline import EvaluationPipeline
from app.experiments.models import PromptVariant
from app.experiments.runner import PromptExperimentRunner
from app.models.gateway import ModelGateway
from app.models.result import GenerationResult
from app.tracking.local import LocalExperimentTracker


class FakeGateway(ModelGateway):
    def __init__(self):
        pass

    def generate_with_context(
        self,
        prompt: str,
        model: str | None = None,
        provider: str | None = None,
        **kwargs,
    ):
        from app.models.gateway import GatewayResult

        generation = GenerationResult(
            text="Paris",
            model=model or "fake-model",
            provider=provider or "fake",
            latency_ms=10.0,
            prompt_tokens=5,
            completion_tokens=1,
            eval_duration_ms=100_000,
        )

        return GatewayResult(
            generation=generation,
            run_id="fake-run-id",
            trace_id="fake-trace-id",
        )


def create_pipeline():
    gateway = FakeGateway()

    evaluator = ExactMatchEvaluator()

    runner = EvaluationRunner(
        evaluators=[evaluator],
    )

    return EvaluationPipeline(
        gateway=gateway,
        runner=runner,
    )


def create_dataset():
    return Dataset(
        name="day4-test",
        version="1.0.0",
        examples=[
            DatasetExample(
                input="What is the capital of France?",
                expected_output="Paris",
                metadata={
                    "case_id": "capital-france",
                },
            ),
        ],
    )


def test_benchmark_to_tracking_flow(tmp_path):
    pipeline = create_pipeline()
    dataset = create_dataset()

    tracker = LocalExperimentTracker(
        log_path=str(
            tmp_path / "benchmark.jsonl"
        )
    )

    benchmark_runner = BenchmarkRunner(
        pipeline=pipeline,
        experiment_tracker=tracker,
    )

    benchmark = benchmark_runner.run(
        dataset=dataset,
        models=[
            BenchmarkModel(
                model="fake-model",
                provider="fake",
            )
        ],
    )

    assert benchmark.total_cases == 1

    result = benchmark.results[0]

    assert result.case_id == "capital-france"
    assert result.output == "Paris"
    assert result.evaluation_score == 1.0
    assert result.passed is True

    experiments = tracker.list_experiments(
        experiment_type="benchmark"
    )

    assert len(experiments) == 1

    experiment = experiments[0]

    assert experiment.status == "success"
    assert experiment.metrics["average_score"] == 1.0
    assert experiment.metrics["pass_rate"] == 1.0


def test_prompt_experiment_to_tracking_flow(tmp_path):
    pipeline = create_pipeline()
    dataset = create_dataset()

    tracker = LocalExperimentTracker(
        log_path=str(
            tmp_path / "prompt.jsonl"
        )
    )

    experiment_runner = PromptExperimentRunner(
        pipeline=pipeline,
        experiment_tracker=tracker,
    )

    result = experiment_runner.run(
        dataset=dataset,
        prompt_variants=[
            PromptVariant(
                name="direct",
                template="{input}",
            ),
            PromptVariant(
                name="concise",
                template=(
                    "Answer briefly: {input}"
                ),
            ),
        ],
        model="fake-model",
        provider="fake",
    )

    assert result.total_cases == 2

    assert all(
        item.evaluation_score == 1.0
        for item in result.results
    )

    experiments = tracker.list_experiments(
        experiment_type="prompt"
    )

    assert len(experiments) == 1

    experiment = experiments[0]

    assert experiment.status == "success"
    assert experiment.metrics["average_score"] == 1.0
    assert experiment.metrics["pass_rate"] == 1.0