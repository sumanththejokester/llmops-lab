from dataclasses import dataclass
from typing import Any


@dataclass
class MetricResult:
    name: str

    score: float

    metadata: dict[str, Any] | None = None