import json
from pathlib import Path


class BaselineLoader:
    def __init__(self, path: str):
        self.path = Path(path)

    def load(self) -> dict[str, float]:
        if not self.path.exists():
            raise FileNotFoundError(
                f"Baseline file was not found: {self.path}"
            )

        data = json.loads(
            self.path.read_text(
                encoding="utf-8"
            )
        )

        if not isinstance(data, dict):
            raise ValueError(
                "Baseline file must contain "
                "a JSON object."
            )

        baselines: dict[str, float] = {}

        for case_id, score in data.items():
            if not isinstance(case_id, str):
                raise ValueError(
                    "Baseline case IDs must be strings."
                )

            if not isinstance(score, (int, float)):
                raise ValueError(
                    f"Baseline score for '{case_id}' "
                    "must be a number."
                )

            score = float(score)

            if not 0.0 <= score <= 1.0:
                raise ValueError(
                    f"Baseline score for '{case_id}' "
                    "must be between 0 and 1."
                )

            baselines[case_id] = score

        return baselines