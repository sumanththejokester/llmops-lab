from pathlib import Path

from app.datasets.dataset import Dataset
from app.datasets.serialization import dataset_hash
from app.datasets.storage import DatasetStorage


class DatasetRegistry:

    def __init__(
        self,
        base_path: str = "data/datasets",
    ):
        self.storage = DatasetStorage(
            base_path=base_path
        )

    def register(
        self,
        dataset: Dataset,
    ) -> str:
        self.storage.save(dataset)

        return dataset_hash(dataset)

    def load(
        self,
        name: str,
        version: str | None = None,
    ) -> Dataset:

        if version is None:
            version = self.latest(name)

            if version is None:
                raise FileNotFoundError(
                    f"No versions found for "
                    f"dataset '{name}'"
                )

        return self.storage.load(
            name=name,
            version=version,
        )

    def list_versions(
        self,
        name: str,
    ) -> list[str]:

        prefix = f"{name}_v"
        versions: list[str] = []

        for path in self.storage.base_path.glob(
            f"{name}_v*.json"
        ):
            if not path.name.startswith(prefix):
                continue

            version = path.stem[len(prefix):]

            versions.append(version)

        return sorted(versions)

    def latest(
        self,
        name: str,
    ) -> str | None:

        versions = self.list_versions(name)

        if not versions:
            return None

        return versions[-1]