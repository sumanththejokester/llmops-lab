import json

from app.benchmark.logger import BenchmarkLogger
from app.benchmark.models import BenchmarkCaseResult, BenchmarkResult


def test_benchmark_logger_persists_result(tmp_path):
    log_path = tmp_path / "benchmarks.jsonl"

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
            )
        ],
        metadata={
            "dataset_id": "general-qa",
            "dataset_version": "1.0.0",
        },
    )

    logger = BenchmarkLogger(str(log_path))
    logger.log(benchmark)

    assert log_path.exists()

    lines = log_path.read_text(encoding="utf-8").splitlines()

    assert len(lines) == 1

    record = json.loads(lines[0])

    assert record["benchmark_id"] == "benchmark-1"
    assert len(record["results"]) == 1
    assert record["results"][0]["case_id"] == "case-1"
    assert record["results"][0]["model"] == "qwen3:4b"
    assert record["results"][0]["evaluation_score"] == 1.0
    assert record["results"][0]["passed"] is True
    assert record["metadata"]["dataset_id"] == "general-qa"