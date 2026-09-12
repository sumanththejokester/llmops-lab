from dataclasses import dataclass, field
from typing import Any


@dataclass
class DatasetExample:
    input: str

    expected_output: str | None = None

    metadata: dict[str, Any] = field(
        default_factory=dict
    )

    tags: list[str] = field(
        default_factory=list
    )