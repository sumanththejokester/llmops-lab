from app.benchmark.models import (
    BenchmarkCaseResult,
    BenchmarkResult,
)
from app.benchmark.report import (
    BenchmarkReport,
)


def test_benchmark_report_creates_model_summary():

    benchmark = BenchmarkResult(
        benchmark_id="benchmark-1",
        results=[
            BenchmarkCaseResult(
                case_id="case-1",
                model="qwen3:4b",
                provider="ollama",
                output="Paris",
                evaluation_score=1.0,
                passed=True,
                latency_ms=100.0,
                prompt_tokens=10,
                completion_tokens=5,
                tokens_per_second=10.0,
            ),
            BenchmarkCaseResult(
                case_id="case-2",
                model="qwen3:4b",
                provider="ollama",
                output="Paris",
                evaluation_score=0.8,
                passed=True,
                latency_ms=200.0,
                prompt_tokens=20,
                completion_tokens=10,
                tokens_per_second=20.0,
            ),
            BenchmarkCaseResult(
                case_id="case-3",
                model="qwen3:4b",
                provider="ollama",
                output="Berlin",
                evaluation_score=0.2,
                passed=False,
                latency_ms=300.0,
                prompt_tokens=30,
                completion_tokens=15,
                tokens_per_second=30.0,
            ),
        ],
    )

    report = BenchmarkReport(
        benchmark
    )

    summaries = report.summaries

    assert len(summaries) == 1

    summary = summaries[0]

    assert summary.model == "qwen3:4b"
    assert summary.provider == "ollama"

    assert summary.total_cases == 3

    assert summary.average_score == 0.6666666666666666

    assert summary.pass_rate == (
        2 / 3
    )

    assert summary.average_latency_ms == 200.0

    assert summary.average_prompt_tokens == 20.0

    assert summary.average_completion_tokens == 10.0

    assert summary.average_tokens_per_second == 20.0


def test_benchmark_report_groups_models():

    benchmark = BenchmarkResult(
        benchmark_id="benchmark-1",
        results=[
            BenchmarkCaseResult(
                case_id="case-1",
                model="model-a",
                provider="ollama",
                output="answer",
                evaluation_score=1.0,
                passed=True,
            ),
            BenchmarkCaseResult(
                case_id="case-2",
                model="model-a",
                provider="ollama",
                output="answer",
                evaluation_score=0.5,
                passed=True,
            ),
            BenchmarkCaseResult(
                case_id="case-1",
                model="model-b",
                provider="ollama",
                output="answer",
                evaluation_score=0.2,
                passed=False,
            ),
        ],
    )

    report = BenchmarkReport(
        benchmark
    )

    summaries = report.summaries

    assert len(summaries) == 2

    model_a = summaries[0]

    model_b = summaries[1]

    assert model_a.model == "model-a"
    assert model_a.average_score == 0.75
    assert model_a.pass_rate == 1.0

    assert model_b.model == "model-b"
    assert model_b.average_score == 0.2
    assert model_b.pass_rate == 0.0