import json
from dataclasses import asdict
from pathlib import Path

from app.experiments.models import PromptExperimentResult


class PromptExperimentLogger:

    def __init__(
        self,
        log_path: str = (
            "data/experiments/experiments.jsonl"
        ),
    ):
        self.log_path = Path(log_path)

        self.log_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

    def log(
        self,
        experiment: PromptExperimentResult,
    ) -> None:

        with self.log_path.open(
            "a",
            encoding="utf-8",
        ) as file:

            file.write(
                json.dumps(
                    asdict(experiment),
                    ensure_ascii=False,
                )
                + "\n"
            )