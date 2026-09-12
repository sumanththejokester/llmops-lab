import json
from dataclasses import dataclass


@dataclass
class JudgeResult:
    correctness: float
    relevance: float
    clarity: float
    reason: str

    @property
    def score(self) -> float:
        return (
            self.correctness
            + self.relevance
            + self.clarity
        ) / 3


class JudgeResponseParser:

    REQUIRED_FIELDS = {
        "correctness",
        "relevance",
        "clarity",
        "reason",
    }

    def parse(
        self,
        response: str,
    ) -> JudgeResult:

        try:
            data = json.loads(response)
        except json.JSONDecodeError as exc:
            raise ValueError(
                "Judge response is not valid JSON"
            ) from exc

        if not isinstance(data, dict):
            raise ValueError(
                "Judge response must be a JSON object"
            )

        missing_fields = (
            self.REQUIRED_FIELDS - data.keys()
        )

        if missing_fields:
            raise ValueError(
                "Judge response is missing required fields: "
                + ", ".join(sorted(missing_fields))
            )

        correctness = self._validate_score(
            data["correctness"],
            "correctness",
        )

        relevance = self._validate_score(
            data["relevance"],
            "relevance",
        )

        clarity = self._validate_score(
            data["clarity"],
            "clarity",
        )

        reason = data["reason"]

        if not isinstance(reason, str):
            raise ValueError(
                "Judge reason must be a string"
            )

        return JudgeResult(
            correctness=correctness,
            relevance=relevance,
            clarity=clarity,
            reason=reason,
        )

    @staticmethod
    def _validate_score(
        value,
        field_name: str,
    ) -> float:

        if isinstance(value, bool):
            raise ValueError(
                f"{field_name} must be a number"
            )

        if not isinstance(value, (int, float)):
            raise ValueError(
                f"{field_name} must be a number"
            )

        value = float(value)

        if not 0.0 <= value <= 1.0:
            raise ValueError(
                f"{field_name} must be between 0 and 1"
            )

        return value