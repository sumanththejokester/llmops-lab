from pathlib import Path

from app.core.run_logger import RunLogger
from app.datasets.dataset import Dataset
from app.datasets.models import DatasetExample
from app.evaluation.deterministic import ExactMatchEvaluator
from app.evaluation.logger import EvaluationLogger
from app.evaluation.pipeline import EvaluationPipeline
from app.evaluation.runner import EvaluationRunner
from app.experiments.models import PromptVariant
from app.experiments.runner import PromptExperimentRunner
from app.models.gateway import ModelGateway
from app.models.result import GenerationResult
import json

from app.experiments.logger import (
    PromptExperimentLogger,
)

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
) -> PromptExperimentRunner:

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

    experiment_logger = PromptExperimentLogger(
        str(
            tmp_path
            / "experiments.jsonl"
        )
    )

    return PromptExperimentRunner(
        pipeline=pipeline,
        experiment_logger=experiment_logger,
    )


def test_prompt_experiment_runner(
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

    prompt_variants = [
        PromptVariant(
            name="concise",
            template=(
                "Answer briefly:\n\n"
                "{input}"
            ),
        ),
        PromptVariant(
            name="detailed",
            template=(
                "Answer the following "
                "question accurately:\n\n"
                "{input}"
            ),
        ),
    ]

    experiment = runner.run(
        dataset=dataset,
        prompt_variants=prompt_variants,
        model="fake-model",
        provider="fake",
    )

    assert experiment.experiment_id

    assert experiment.model == "fake-model"

    assert experiment.provider == "fake"

    assert experiment.prompt_variants == [
        "concise",
        "detailed",
    ]

    assert experiment.total_cases == 4

    assert experiment.metadata[
        "dataset_id"
    ] == "capital-qa"

    assert experiment.metadata[
        "dataset_version"
    ] == "1.0.0"

    assert experiment.metadata[
        "prompt_variant_count"
    ] == 2

    assert experiment.metadata[
        "case_count"
    ] == 2

    for result in experiment.results:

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

        experiment_log_path = (
            tmp_path
            / "experiments.jsonl"
        )

        assert experiment_log_path.exists()

        lines = experiment_log_path.read_text(
            encoding="utf-8"
        ).splitlines()

        assert len(lines) == 1

        record = json.loads(lines[0])

        assert (
            record["experiment_id"]
            == experiment.experiment_id
        )

        assert (
            record["model"]
            == "fake-model"
        )

        assert (
            record["provider"]
            == "fake"
        )

        assert record[
            "prompt_variants"
        ] == [
            "concise",
            "detailed",
        ]

        assert len(
            record["results"]
        ) == 4

        assert (
            record["metadata"]["dataset_id"]
            == "capital-qa"
        )

        assert (
            record["metadata"]["dataset_version"]
            == "1.0.0"
        )

def test_prompt_experiment_requires_unique_variant_names(
    tmp_path: Path,
):

    runner = build_runner(tmp_path)

    dataset = Dataset(
        name="test",
        version="1.0.0",
        examples=[
            DatasetExample(
                input="Question",
                expected_output="Paris",
            )
        ],
    )

    prompt_variants = [
        PromptVariant(
            name="same",
            template="{input}",
        ),
        PromptVariant(
            name="same",
            template="Answer: {input}",
        ),
    ]

    try:
        runner.run(
            dataset=dataset,
            prompt_variants=prompt_variants,
            model="fake-model",
            provider="fake",
        )
        assert False, "Expected ValueError"
    except ValueError as exc:
        assert (
            str(exc)
            == "Prompt variant names must be unique"
        )


def test_prompt_experiment_rejects_empty_model(
    tmp_path: Path,
):

    runner = build_runner(tmp_path)

    dataset = Dataset(
        name="test",
        version="1.0.0",
        examples=[
            DatasetExample(
                input="Question",
                expected_output="Paris",
            )
        ],
    )

    prompt_variants = [
        PromptVariant(
            name="default",
            template="{input}",
        )
    ]

    try:
        runner.run(
            dataset=dataset,
            prompt_variants=prompt_variants,
            model="",
            provider="fake",
        )
        assert False, "Expected ValueError"
    except ValueError as exc:
        assert (
            str(exc)
            == "Model name must not be empty"
        )


def test_prompt_experiment_rejects_empty_dataset(
    tmp_path: Path,
):

    runner = build_runner(tmp_path)

    dataset = Dataset(
        name="empty",
        version="1.0.0",
        examples=[],
    )

    prompt_variants = [
        PromptVariant(
            name="default",
            template="{input}",
        )
    ]

    try:
        runner.run(
            dataset=dataset,
            prompt_variants=prompt_variants,
            model="fake-model",
            provider="fake",
        )
        assert False, "Expected ValueError"
    except ValueError as exc:
        assert (
            str(exc)
            == "Dataset must contain at least one example"
        )
