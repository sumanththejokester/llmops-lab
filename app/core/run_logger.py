import json
from pathlib import Path

from app.core.run import RunRecord


class RunLogger:

    def __init__(self, log_path: str):
        self.log_path = Path(log_path)

        self.log_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

    def log(self, run: RunRecord) -> None:
        with self.log_path.open(
            "a",
            encoding="utf-8",
        ) as file:
            file.write(
                json.dumps(
                    run.to_dict(),
                    ensure_ascii=False,
                )
                + "\n"
            )