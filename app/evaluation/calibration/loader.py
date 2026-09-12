import json
from pathlib import Path

from app.evaluation.calibration.models import (
    CalibrationCase,
)


def load_calibration_cases(
    path: str | Path,
) -> list[CalibrationCase]:

    path = Path(path)

    with path.open(
        "r",
        encoding="utf-8",
    ) as file:
        data = json.load(file)

    if not isinstance(data, list):
        raise ValueError(
            "Calibration dataset must be a JSON array"
        )

    cases = []

    for item in data:
        cases.append(
            CalibrationCase(
                case_id=item["case_id"],
                input_text=item["input_text"],
                output=item["output"],
                expected_output=item.get(
                    "expected_output"
                ),
                expected_score=float(
                    item["expected_score"]
                ),
            )
        )

    return cases