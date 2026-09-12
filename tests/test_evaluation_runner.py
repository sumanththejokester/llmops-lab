import pytest

from app.evaluation.deterministic import (
    ContainsEvaluator,
    ExactMatchEvaluator,
)
from app.evaluation.report import EvaluationReport
from app.evaluation.runner import EvaluationRunner
from app.evaluation.logger import EvaluationLogger
from app.evaluation.result import MetricResult

class FakeEvaluator:

    @property
    def name(self) -> str:
        return "fake_metric"

    def evaluate(
        self,
        input_text: str,
        output: str,
        expected_output: str | None = None,
    ) -> MetricResult:

        return MetricResult(
            name=self.name,
            score=0.9,
        )

def test_runner_executes_evaluator():
    runner = EvaluationRunner(
        evaluators=[
            ExactMatchEvaluator(),
        ]
    )

    report = runner.evaluate(
        input_text="What is 2 + 2?",
        output="4",
        expected_output="4",
    )

    assert isinstance(
        report,
        EvaluationReport,
    )

    assert report.scores["exact_match"] == 1.0
    assert report.aggregate_score == 1.0
    assert report.passed is True


def test_runner_executes_multiple_evaluators():
    runner = EvaluationRunner(
        evaluators=[
            ExactMatchEvaluator(),
            ContainsEvaluator(),
        ]
    )

    report = runner.evaluate(
        input_text="What is the capital of France?",
        output="The capital of France is Paris.",
        expected_output="Paris",
    )

    assert len(report.results) == 2

    assert report.scores["exact_match"] == 0.0
    assert report.scores["contains"] == 1.0

    assert report.aggregate_score == pytest.approx(
        0.5
    )


def test_runner_returns_failure_scores():
    runner = EvaluationRunner(
        evaluators=[
            ExactMatchEvaluator(),
        ]
    )

    report = runner.evaluate(
        input_text="Question",
        output="wrong",
        expected_output="correct",
    )

    assert report.scores["exact_match"] == 0.0
    assert report.aggregate_score == 0.0


def test_runner_applies_threshold():
    runner = EvaluationRunner(
        evaluators=[
            ExactMatchEvaluator(),
        ]
    )

    report = runner.evaluate(
        input_text="Question",
        output="wrong",
        expected_output="correct",
        threshold=0.5,
    )

    assert report.passed is False


def test_runner_rejects_duplicate_evaluator_names():
    with pytest.raises(
        ValueError,
        match="Evaluator names must be unique",
    ):
        EvaluationRunner(
            evaluators=[
                ExactMatchEvaluator(),
                ExactMatchEvaluator(),
            ]
        )
        
def test_evaluate_and_persist(tmp_path):

    logger = EvaluationLogger(
        log_path=str(
            tmp_path
            / "evaluations.jsonl"
        )
    )

    evaluator = FakeEvaluator(
    )

    runner = EvaluationRunner(
        evaluators=[evaluator],
        evaluation_logger=logger,
    )

    record = runner.evaluate_and_persist(
        input_text="question",
        output="answer",
        expected_output="expected",
        run_id="run-123",
        trace_id="trace-123",
        dataset_id="qa-dataset",
        dataset_version="1.0.0",
        model="qwen3:4b",
        provider="ollama",
    )

    assert record.evaluation_id
    assert record.run_id == "run-123"
    assert record.trace_id == "trace-123"

    assert record.dataset_id == "qa-dataset"
    assert record.dataset_version == "1.0.0"

    assert record.model == "qwen3:4b"
    assert record.provider == "ollama"

    assert record.report is not None
    assert record.report.aggregate_score == 0.9

    assert (
        tmp_path
        / "evaluations.jsonl"
    ).exists()