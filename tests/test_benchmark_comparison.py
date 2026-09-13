from app.benchmark.comparison import BenchmarkComparator
from app.benchmark.report import ModelBenchmarkSummary
import pytest

def test_compare_models():

    summaries = [
        ModelBenchmarkSummary(
            model="model-a",
            provider="ollama",
            total_cases=10,
            average_score=0.80,
            pass_rate=0.80,
            average_latency_ms=100.0,
            average_prompt_tokens=20.0,
            average_completion_tokens=30.0,
            average_tokens_per_second=15.0,
        ),
        ModelBenchmarkSummary(
            model="model-b",
            provider="ollama",
            total_cases=10,
            average_score=0.90,
            pass_rate=0.90,
            average_latency_ms=150.0,
            average_prompt_tokens=20.0,
            average_completion_tokens=30.0,
            average_tokens_per_second=12.0,
        ),
    ]

    comparisons = BenchmarkComparator.compare(
        summaries
    )

    assert len(comparisons) == 2

    assert comparisons[0].model == "model-a"
    assert comparisons[0].average_score == 0.80

    assert comparisons[1].model == "model-b"
    assert comparisons[1].average_score == 0.90


def test_rank_by_score():

    comparisons = [
        # Create these through ModelBenchmarkSummary
        # so the test exercises the public API.
        *BenchmarkComparator.compare(
            [
                ModelBenchmarkSummary(
                    model="model-a",
                    provider="ollama",
                    total_cases=10,
                    average_score=0.80,
                    pass_rate=0.80,
                    average_latency_ms=100.0,
                    average_prompt_tokens=20.0,
                    average_completion_tokens=30.0,
                    average_tokens_per_second=15.0,
                ),
                ModelBenchmarkSummary(
                    model="model-b",
                    provider="ollama",
                    total_cases=10,
                    average_score=0.95,
                    pass_rate=0.90,
                    average_latency_ms=150.0,
                    average_prompt_tokens=20.0,
                    average_completion_tokens=30.0,
                    average_tokens_per_second=12.0,
                ),
                ModelBenchmarkSummary(
                    model="model-c",
                    provider="ollama",
                    total_cases=10,
                    average_score=0.70,
                    pass_rate=0.70,
                    average_latency_ms=80.0,
                    average_prompt_tokens=20.0,
                    average_completion_tokens=30.0,
                    average_tokens_per_second=20.0,
                ),
            ]
        )
    ]

    ranked = BenchmarkComparator.rank_by_score(
        comparisons
    )

    assert [
        comparison.model
        for comparison in ranked
    ] == [
        "model-b",
        "model-a",
        "model-c",
    ]


def test_best_model():

    summaries = [
        ModelBenchmarkSummary(
            model="model-a",
            provider="ollama",
            total_cases=10,
            average_score=0.80,
            pass_rate=0.80,
            average_latency_ms=100.0,
            average_prompt_tokens=20.0,
            average_completion_tokens=30.0,
            average_tokens_per_second=15.0,
        ),
        ModelBenchmarkSummary(
            model="model-b",
            provider="ollama",
            total_cases=10,
            average_score=0.95,
            pass_rate=0.90,
            average_latency_ms=150.0,
            average_prompt_tokens=20.0,
            average_completion_tokens=30.0,
            average_tokens_per_second=12.0,
        ),
    ]

    comparisons = BenchmarkComparator.compare(
        summaries
    )

    best = BenchmarkComparator.best_model(
        comparisons
    )

    assert best is not None
    assert best.model == "model-b"
    assert best.average_score == 0.95


def test_best_model_returns_none_for_empty_input():

    best = BenchmarkComparator.best_model([])

    assert best is None

from app.benchmark.models import (
    BenchmarkCaseResult,
    BenchmarkResult,
)


def test_compare_benchmark_builds_comparisons():

    benchmark = BenchmarkResult(
        benchmark_id="benchmark-1",
        results=[
            BenchmarkCaseResult(
                case_id="case-1",
                model="model-a",
                provider="ollama",
                output="answer",
                evaluation_score=0.8,
                passed=True,
            ),
            BenchmarkCaseResult(
                case_id="case-2",
                model="model-a",
                provider="ollama",
                output="answer",
                evaluation_score=0.6,
                passed=True,
            ),
            BenchmarkCaseResult(
                case_id="case-1",
                model="model-b",
                provider="ollama",
                output="answer",
                evaluation_score=0.9,
                passed=True,
            ),
        ],
    )

    comparisons = BenchmarkComparator.compare_benchmark(
        benchmark
    )

    assert len(comparisons) == 2

    assert comparisons[0].model == "model-a"
    assert comparisons[0].average_score == 0.7

    assert comparisons[1].model == "model-b"
    assert comparisons[1].average_score == 0.9

def test_efficiency_score():

    summaries = [
        ModelBenchmarkSummary(
            model="model-a",
            provider="ollama",
            total_cases=10,
            average_score=0.90,
            pass_rate=0.90,
            average_latency_ms=100.0,
            average_prompt_tokens=20.0,
            average_completion_tokens=30.0,
            average_tokens_per_second=15.0,
        )
    ]

    comparisons = BenchmarkComparator.compare(
        summaries
    )

    assert comparisons[0].efficiency_score == pytest.approx(0.009)
