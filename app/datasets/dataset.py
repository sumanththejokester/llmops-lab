from dataclasses import dataclass, field
from typing import Any

from app.datasets.models import DatasetExample


@dataclass
class Dataset:
    name: str

    version: str

    examples: list[DatasetExample] = field(
        default_factory=list
    )

    description: str | None = None

    metadata: dict[str, Any] = field(
        default_factory=dict
    )

    def add_example(
        self,
        example: DatasetExample,
    ) -> None:
        self.examples.append(example)

    @property
    def size(self) -> int:
        return len(self.examples)