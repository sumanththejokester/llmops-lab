import json
from pathlib import Path

from app.core.run_logger import RunLogger
from app.evaluation.deterministic import (
    ExactMatchEvaluator,
)
from app.evaluation.logger import EvaluationLogger
from app.evaluation.pipeline import (
    EvaluationPipeline,
)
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
            latency_ms=25.0,
            prompt_tokens=10,
            completion_tokens=5,
            eval_duration_ms=1000.0,
        )


def test_pipeline_runs_generation_and_evaluation(
    tmp_path: Path,
):

    run_log_path = (
        tmp_path / "runs.jsonl"
    )

    evaluation_log_path = (
        tmp_path / "evaluations.jsonl"
    )

    gateway = ModelGateway(
        run_logger=RunLogger(
            str(run_log_path)
        )
    )

    gateway.providers["fake"] = FakeProvider()

    runner = EvaluationRunner(
        evaluators=[
            ExactMatchEvaluator()
        ],
        evaluation_logger=EvaluationLogger(
            str(evaluation_log_path)
        ),
    )

    pipeline = EvaluationPipeline(
        gateway=gateway,
        runner=runner,
    )

    result = pipeline.run(
        input_text=(
            "What is the capital of France?"
        ),
        expected_output="Paris",
        model="fake-model",
        provider="fake",
        dataset_id="demo-dataset",
        dataset_version="1.0.0",
    )

    assert result.generation.text == "Paris"

    assert result.generation.model == (
        "fake-model"
    )

    assert result.generation.provider == (
        "fake"
    )

    assert result.evaluation.run_id

    assert result.evaluation.trace_id

    assert result.evaluation.run_id != (
        "unknown"
    )

    assert result.evaluation.trace_id != (
        "unknown"
    )

    assert result.evaluation.report is not None

    assert (
        result.evaluation.report.aggregate_score
        == 1.0
    )

    assert result.evaluation.report.passed is True

    assert result.evaluation.dataset_id == (
        "demo-dataset"
    )

    assert result.evaluation.dataset_version == (
        "1.0.0"
    )

    assert result.evaluation.model == (
        "fake-model"
    )

    assert result.evaluation.provider == (
        "fake"
    )

    assert run_log_path.exists()
    assert evaluation_log_path.exists()

    run_lines = (
        run_log_path
        .read_text(encoding="utf-8")
        .splitlines()
    )

    evaluation_lines = (
        evaluation_log_path
        .read_text(encoding="utf-8")
        .splitlines()
    )

    assert len(run_lines) == 1
    assert len(evaluation_lines) == 1

    run = json.loads(run_lines[0])
    evaluation = json.loads(
        evaluation_lines[0]
    )

    assert run["run_id"] == (
        result.evaluation.run_id
    )

    assert run["trace_id"] == (
        result.evaluation.trace_id
    )

    assert evaluation["run_id"] == (
        run["run_id"]
    )

    assert evaluation["trace_id"] == (
        run["trace_id"]
    )