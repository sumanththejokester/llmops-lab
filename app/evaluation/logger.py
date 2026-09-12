import json
from pathlib import Path

from app.evaluation.record import EvaluationRecord


class EvaluationLogger:

    def __init__(
        self,
        log_path: str = "data/evaluations/evaluations.jsonl",
    ):
        self.log_path = Path(log_path)

        self.log_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

    def log(
        self,
        evaluation: EvaluationRecord,
    ) -> None:

        with self.log_path.open(
            "a",
            encoding="utf-8",
        ) as file:

            file.write(
                json.dumps(
                    evaluation.to_dict(),
                    ensure_ascii=False,
                )
                + "\n"
            )