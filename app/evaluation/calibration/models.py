from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CalibrationCase:
    case_id: str

    input_text: str
    output: str
    expected_output: str | None

    expected_score: float

    metadata: dict[str, Any] | None = None


@dataclass(frozen=True)
class CalibrationResult:
    case_id: str

    expected_score: float
    actual_score: float

    absolute_error: float

    passed: bool

    metadata: dict[str, Any] | None = None