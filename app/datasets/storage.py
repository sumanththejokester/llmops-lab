import json
from pathlib import Path

from app.datasets.dataset import Dataset
from app.datasets.serialization import (
    dataset_from_dict,
    dataset_to_json,
)


class DatasetStorage:

    def __init__(
        self,
        base_path: str = "data/datasets",
    ):
        self.base_path = Path(base_path)

        self.base_path.mkdir(
            parents=True,
            exist_ok=True,
        )

    def save(
        self,
        dataset: Dataset,
    ) -> Path:

        filename = (
            f"{dataset.name}_v{dataset.version}.json"
        )

        path = self.base_path / filename

        path.write_text(
            dataset_to_json(dataset),
            encoding="utf-8",
        )

        return path

    def load(
        self,
        name: str,
        version: str,
    ) -> Dataset:

        filename = (
            f"{name}_v{version}.json"
        )

        path = self.base_path / filename

        if not path.exists():
            raise FileNotFoundError(
                f"Dataset '{name}' version "
                f"'{version}' was not found"
            )

        data = json.loads(
            path.read_text(
                encoding="utf-8"
            )
        )

        return dataset_from_dict(data)