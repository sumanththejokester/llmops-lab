import json
from pathlib import Path

from app.benchmark.logger import BenchmarkLogger
from app.benchmark.models import BenchmarkModel
from app.benchmark.runner import BenchmarkRunner
from app.core.run_logger import RunLogger
from app.datasets.dataset import Dataset
from app.datasets.models import DatasetExample
from app.evaluation.deterministic import ExactMatchEvaluator
from app.evaluation.logger import EvaluationLogger
from app.evaluation.pipeline import EvaluationPipeline
from app.evaluation.runner import EvaluationRunner
from app.models.gateway import ModelGateway
from app.models.result import GenerationResult


class FakeProvider:

    def generate(
        self,
        prompt: str,
        model: str,
        **kwargs,
    ) -> GenerationResult:

        return GenerationResult(
            text="Paris",
            model=model,
            provider="fake",
            latency_ms=100.0,
            prompt_tokens=10,
            completion_tokens=5,
            eval_duration_ms=500.0,
        )


def build_runner(
    tmp_path: Path,
) -> BenchmarkRunner:

    gateway = ModelGateway(
        run_logger=RunLogger(
            str(tmp_path / "runs.jsonl")
        )
    )

    gateway.providers["fake"] = FakeProvider()

    evaluation_runner = EvaluationRunner(
        evaluators=[
            ExactMatchEvaluator()
        ],
        evaluation_logger=EvaluationLogger(
            str(
                tmp_path
                / "evaluations.jsonl"
            )
        ),
    )

    pipeline = EvaluationPipeline(
        gateway=gateway,
        runner=evaluation_runner,
    )

    benchmark_logger = BenchmarkLogger(
        str(
            tmp_path
            / "benchmarks.jsonl"
        )
    )

    return BenchmarkRunner(
        pipeline=pipeline,
        benchmark_logger=benchmark_logger,
    )


def test_benchmark_runner(
    tmp_path: Path,
):

    dataset = Dataset(
        name="capital-qa",
        version="1.0.0",
        examples=[
            DatasetExample(
                input=(
                    "What is the capital of France?"
                ),
                expected_output="Paris",
                metadata={
                    "case_id": "capital-france"
                },
            ),
            DatasetExample(
                input=(
                    "Name the capital of France."
                ),
                expected_output="Paris",
                metadata={
                    "case_id": "capital-france-2"
                },
            ),
        ],
    )

    runner = build_runner(
        tmp_path
    )

    benchmark = runner.run(
        dataset=dataset,
        models=[
            BenchmarkModel(
                model="fake-model",
                provider="fake",
            )
        ],
    )

    assert benchmark.benchmark_id

    assert benchmark.total_cases == 2

    assert benchmark.metadata[
        "dataset_id"
    ] == "capital-qa"

    assert benchmark.metadata[
        "dataset_version"
    ] == "1.0.0"

    assert benchmark.metadata[
        "model_count"
    ] == 1

    assert benchmark.metadata[
        "case_count"
    ] == 2

    for result in benchmark.results:

        assert result.model == (
            "fake-model"
        )

        assert result.provider == "fake"

        assert result.output == "Paris"

        assert result.evaluation_score == 1.0

        assert result.passed is True

        assert result.latency_ms == 100.0

        assert result.prompt_tokens == 10

        assert result.completion_tokens == 5

        assert result.tokens_per_second == 10.0

        assert result.evaluation_id

        assert result.run_id
        assert result.trace_id

        assert result.run_id != "unknown"
        assert result.trace_id != "unknown"

    benchmark_log_path = (
        tmp_path
        / "benchmarks.jsonl"
    )

    assert benchmark_log_path.exists()

    lines = benchmark_log_path.read_text(
        encoding="utf-8"
    ).splitlines()

    assert len(lines) == 1

    record = json.loads(lines[0])

    assert (
        record["benchmark_id"]
        == benchmark.benchmark_id
    )

    assert len(record["results"]) == 2

    assert (
        record["metadata"]["dataset_id"]
        == "capital-qa"
    )

    assert (
        record["metadata"]["dataset_version"]
        == "1.0.0"
    )

    assert (
        record["results"][0]["model"]
        == "fake-model"
    )

    assert (
        record["results"][0]["evaluation_score"]
        == 1.0
    )

    assert (
        record["results"][0]["passed"]
        is True
    )


class MemoryCheckpoint:
    def __init__(self):
        self.rows = {}

    def get_compatible(self, job_id, operation_type, case_id, identity):
        return self.rows.get((job_id, operation_type, case_id, json.dumps(identity, sort_keys=True)))

    def put(self, job_id, operation_type, case_id, identity, result, attempt_number):
        self.rows[(job_id, operation_type, case_id, json.dumps(identity, sort_keys=True))] = result


def test_benchmark_runner_reuses_compatible_case_checkpoints(tmp_path: Path):
    dataset = Dataset(
        name="checkpoint-qa",
        version="1.0.0",
        examples=[DatasetExample(input="capital?", expected_output="Paris", metadata={"case_id": "case-1"})],
    )
    checkpoint = MemoryCheckpoint()
    runner = build_runner(tmp_path)
    runner.run(dataset, [BenchmarkModel("fake-model", "fake")], checkpoint_repository=checkpoint, checkpoint_job_id="job-1")

    class FailingPipeline:
        def run(self, **kwargs):
            raise AssertionError("compatible checkpoint was not reused")

    resumed = BenchmarkRunner(FailingPipeline()).run(
        dataset,
        [BenchmarkModel("fake-model", "fake")],
        checkpoint_repository=checkpoint,
        checkpoint_job_id="job-1",
    )
    assert resumed.total_cases == 1
    assert resumed.results[0].output == "Paris"
