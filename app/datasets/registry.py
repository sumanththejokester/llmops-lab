from pathlib import Path

from app.datasets.dataset import Dataset
from app.datasets.serialization import dataset_hash
from app.datasets.storage import DatasetStorage
import re

_SAFE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
_SAFE_VERSION = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$")


class DatasetRegistry:

    def __init__(
        self,
        base_path: str = "data/datasets",
        repository=None,
    ):
        self.storage = DatasetStorage(
            base_path=base_path
        )
        self.repository = repository

    def register(self, dataset: Dataset, *, tenant_id: str | None = None) -> str:
        if self.repository is not None:
            return self.repository.register(dataset, tenant_id=tenant_id)
        self.storage.save(dataset)

        return dataset_hash(dataset)

    def load(
        self,
        name: str,
        version: str | None = None,
        *,
        tenant_id: str | None = None,
    ) -> Dataset:

        if version is None:
            version = self.latest(name, tenant_id=tenant_id)

            if version is None:
                raise FileNotFoundError(
                    f"No versions found for "
                    f"dataset '{name}'"
                )

        if self.repository is not None:
            return self.repository.load(name, version, tenant_id=tenant_id)
        return self.storage.load(
            name=name,
            version=version,
        )

    def list_versions(
        self,
        name: str,
        *,
        tenant_id: str | None = None,
    ) -> list[str]:

        if not _SAFE_NAME.fullmatch(name):
            raise ValueError("Invalid dataset name.")
        if self.repository is not None:
            return self.repository.list_versions(name, tenant_id=tenant_id)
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

    def list_names(self, *, tenant_id: str | None = None) -> list[str]:
        if self.repository is not None:
            return self.repository.list_names(tenant_id=tenant_id)
        names = set()
        for path in self.storage.base_path.glob("*_v*.json"):
            stem, separator, _ = path.stem.rpartition("_v")
            if separator and stem:
                names.add(stem)
        return sorted(names)

    def latest(
        self,
        name: str,
        *,
        tenant_id: str | None = None,
    ) -> str | None:

        versions = self.list_versions(name, tenant_id=tenant_id)

        if not versions:
            return None

        return versions[-1]
