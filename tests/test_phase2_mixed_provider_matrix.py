from dataclasses import dataclass
from pathlib import Path

from app.benchmark.models import BenchmarkModel
from app.benchmark.runner import BenchmarkRunner
from app.datasets.dataset import Dataset
from app.datasets.models import DatasetExample
from app.evaluation.calibration.models import CalibrationCase
from app.evaluation.calibration.runner import JudgeCalibrationRunner
from app.evaluation.deterministic import ExactMatchEvaluator
from app.evaluation.judge.config import JudgeConfig
from app.evaluation.judge.evaluator import LLMJudgeEvaluator
from app.evaluation.logger import EvaluationLogger
from app.evaluation.pipeline import EvaluationPipeline
from app.evaluation.record import EvaluationRecord
from app.evaluation.report import EvaluationReport
from app.evaluation.result import MetricResult
from app.evaluation.runner import EvaluationRunner
from app.experiments.models import PromptVariant
from app.experiments.runner import PromptExperimentRunner
from app.models.gateway import GatewayResult, ModelGateway
from app.models.result import GenerationResult
from app.rag.citations.builder import CitationBuilder
from app.rag.context.models import ContextResult
from app.rag.generation.models import RAGGenerationConfig
from app.rag.generation.service import RAGGenerationService
from app.rag.prompting.models import PromptResult
from app.rag_evaluation.llm_judge import RAGLLMJudge
from app.regression.models import RegressionCase
from app.regression.runner import RegressionRunner


class RecordingGateway(ModelGateway):
    def __init__(self, text: str = "Paris") -> None:
        self.calls: list[dict] = []
        self.text = text

    def generate(self, prompt, model=None, provider=None, **kwargs):
        self.calls.append(
            {
                "prompt": prompt,
                "model": model,
                "provider": provider,
                "kwargs": kwargs,
            }
        )
        text = self.text
        if kwargs.get("format") == "json":
            text = (
                '{"answer_relevance":0.9,"faithfulness":0.8,'
                '"correctness":0.9}'
            )
        if kwargs.get("format") and isinstance(kwargs["format"], dict):
            text = (
                '{"correctness":0.9,"relevance":0.9,'
                '"clarity":0.9,"reason":"supported"}'
            )
        return GenerationResult(
            text=text,
            model=model or "returned-model",
            provider=provider or "returned-provider",
            latency_ms=5.0,
        )

    def generate_with_context(
        self,
        prompt,
        model=None,
        provider=None,
        **kwargs,
    ):
        generation = self.generate(
            prompt=prompt,
            model=model,
            provider=provider,
            **kwargs,
        )
        return GatewayResult(
            generation=generation,
            run_id="matrix-run",
            trace_id="matrix-trace",
        )


def _dataset() -> Dataset:
    return Dataset(
        name="phase2-matrix",
        version="1.0",
        examples=[
            DatasetExample(
                input="What is the capital of France?",
                expected_output="Paris",
                metadata={"case_id": "capital"},
            )
        ],
    )


def _pipeline(tmp_path: Path, gateway: RecordingGateway) -> EvaluationPipeline:
    return EvaluationPipeline(
        gateway=gateway,
        runner=EvaluationRunner(
            evaluators=[ExactMatchEvaluator()],
            evaluation_logger=EvaluationLogger(
                str(tmp_path / "evaluations.jsonl")
            ),
        ),
    )


def test_evaluation_target_and_judge_keep_independent_roles(tmp_path):
    target_gateway = RecordingGateway()
    pipeline = _pipeline(tmp_path, target_gateway)
    result = pipeline.run(
        "What is the capital of France?",
        expected_output="Paris",
        provider="groq",
        model="target-model",
    )
    assert result.generation.provider == "groq"
    assert result.generation.model == "target-model"
    assert target_gateway.calls[0]["provider"] == "groq"
    assert target_gateway.calls[0]["model"] == "target-model"

    judge_gateway = RecordingGateway(
        '{"correctness":0.9,"relevance":0.8,"clarity":0.9,"reason":"ok"}'
    )
    judge = LLMJudgeEvaluator(
        judge_gateway,
        model="judge-model",
        provider="openrouter",
        config=JudgeConfig(num_predict=32),
    )
    judge.evaluate("question", "answer", "expected")
    assert judge_gateway.calls[0]["provider"] == "openrouter"
    assert judge_gateway.calls[0]["model"] == "judge-model"


def test_rag_generation_and_rag_judge_keep_independent_roles():
    generation_gateway = RecordingGateway("generated answer")
    service = RAGGenerationService(generation_gateway)
    service.generate(
        PromptResult(
            system_prompt="system",
            user_prompt="user",
            full_prompt="context",
        ),
        RAGGenerationConfig(
            provider="ollama",
            model="local-target",
            max_tokens=16,
        ),
    )
    assert generation_gateway.calls[0]["provider"] == "ollama"
    assert generation_gateway.calls[0]["model"] == "local-target"

    judge_gateway = RecordingGateway()
    RAGLLMJudge(
        judge_gateway,
        provider="groq",
        model="judge-model",
        max_tokens=16,
    ).evaluate("q", "a", ["context"], "expected")
    assert judge_gateway.calls[0]["provider"] == "groq"
    assert judge_gateway.calls[0]["model"] == "judge-model"


def test_benchmark_experiment_and_regression_forward_target_roles(tmp_path):
    dataset = _dataset()

    benchmark_pipeline = RecordingPipeline()
    benchmark = BenchmarkRunner(benchmark_pipeline).run(
        dataset,
        [BenchmarkModel(model="benchmark-target", provider="ollama")],
    )
    assert benchmark.total_cases == 1
    assert benchmark_pipeline.calls[0]["provider"] == "ollama"
    assert benchmark_pipeline.calls[0]["model"] == "benchmark-target"

    experiment_pipeline = RecordingPipeline()
    experiment = PromptExperimentRunner(experiment_pipeline).run(
        dataset,
        [PromptVariant(name="concise", template="{input}")],
        model="experiment-target",
        provider="groq",
    )
    assert experiment.total_cases == 1
    assert experiment_pipeline.calls[0]["provider"] == "groq"
    assert experiment_pipeline.calls[0]["model"] == "experiment-target"

    regression_pipeline = RecordingPipeline()
    RegressionRunner(regression_pipeline).run(
        [RegressionCase("regression", "input", "expected")],
        model="regression-target",
        provider="openrouter",
    )
    assert regression_pipeline.calls[0]["provider"] == "openrouter"
    assert regression_pipeline.calls[0]["model"] == "regression-target"


def test_judge_calibration_uses_configured_judge_gateway():
    gateway = RecordingGateway(
        '{"correctness":0.9,"relevance":0.9,"clarity":0.9,"reason":"ok"}'
    )
    evaluator = LLMJudgeEvaluator(
        gateway,
        model="calibration-judge",
        provider="groq",
        config=JudgeConfig(num_predict=32),
    )
    report = JudgeCalibrationRunner(evaluator).run(
        [
            CalibrationCase(
                "calibration",
                "question",
                "answer",
                "expected",
                0.9,
            )
        ]
    )
    assert report.passed is True
    assert gateway.calls[0]["provider"] == "groq"
    assert gateway.calls[0]["model"] == "calibration-judge"


@dataclass
class RecordingPipeline:
    calls: list[dict] | None = None

    def __post_init__(self):
        self.calls = []

    def run(self, **kwargs):
        self.calls.append(kwargs)
        return type(
            "PipelineResult",
            (),
            {
                "generation": GenerationResult(
                    text="expected",
                    model=kwargs.get("model"),
                    provider=kwargs.get("provider"),
                    latency_ms=5.0,
                ),
                "evaluation": EvaluationRecord(
                    evaluation_id="evaluation",
                    run_id="run",
                    trace_id="trace",
                    model=kwargs.get("model"),
                    provider=kwargs.get("provider"),
                    report=EvaluationReport(
                        aggregate_score=1.0,
                        passed=True,
                        results=[
                            MetricResult(name="exact_match", score=1.0)
                        ],
                    ),
                ),
            },
        )()
