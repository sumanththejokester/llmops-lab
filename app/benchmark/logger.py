import json
from dataclasses import asdict
from pathlib import Path

from app.benchmark.models import BenchmarkResult


class BenchmarkLogger:
    def __init__(self, log_path: str = "data/benchmarks/benchmarks.jsonl"):
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def log(self, benchmark: BenchmarkResult) -> None:
        with self.log_path.open("a", encoding="utf-8") as file:
            file.write(
                json.dumps(
                    asdict(benchmark),
                    ensure_ascii=False,
                )
                + "\n"
            )