from app.benchmark.models import (
    BenchmarkCaseResult,
    BenchmarkModel,
    BenchmarkResult,
)


def test_benchmark_model_defaults():

    model = BenchmarkModel(
        model="qwen3:4b"
    )

    assert model.model == "qwen3:4b"
    assert model.provider == "ollama"
    assert model.generation_kwargs == {}


def test_benchmark_model_accepts_generation_kwargs():

    model = BenchmarkModel(
        model="qwen3:4b",
        provider="ollama",
        generation_kwargs={
            "options": {
                "temperature": 0.0
            }
        },
    )

    assert model.generation_kwargs[
        "options"
    ]["temperature"] == 0.0


def test_benchmark_case_result():

    result = BenchmarkCaseResult(
        case_id="case-1",
        model="qwen3:4b",
        provider="ollama",
        output="Paris",
        evaluation_score=1.0,
        passed=True,
        latency_ms=500.0,
        prompt_tokens=10,
        completion_tokens=5,
        tokens_per_second=10.0,
        evaluation_id="evaluation-1",
        run_id="run-1",
        trace_id="trace-1",
    )

    assert result.case_id == "case-1"
    assert result.evaluation_score == 1.0
    assert result.passed is True
    assert result.run_id == "run-1"
    assert result.trace_id == "trace-1"


def test_benchmark_result():

    case_result = BenchmarkCaseResult(
        case_id="case-1",
        model="qwen3:4b",
        provider="ollama",
        output="Paris",
        evaluation_score=1.0,
        passed=True,
    )

    benchmark = BenchmarkResult(
        benchmark_id="benchmark-1",
        results=[case_result],
    )

    assert benchmark.benchmark_id == (
        "benchmark-1"
    )

    assert benchmark.total_cases == 1
    assert benchmark.results[0] == case_result