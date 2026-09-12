from pathlib import Path

from app.datasets.dataset import Dataset
from app.datasets.models import DatasetExample
from app.datasets.registry import DatasetRegistry


def create_dataset(
    version: str,
) -> Dataset:

    dataset = Dataset(
        name="llmops_eval",
        version=version,
    )

    dataset.add_example(
        DatasetExample(
            input=f"Question for {version}"
        )
    )

    return dataset


def test_register_returns_dataset_hash(
    tmp_path: Path,
):
    registry = DatasetRegistry(
        base_path=str(tmp_path)
    )

    dataset = create_dataset("1.0")

    fingerprint = registry.register(
        dataset
    )

    assert fingerprint
    assert len(fingerprint) == 64


def test_registry_lists_versions(
    tmp_path: Path,
):
    registry = DatasetRegistry(
        base_path=str(tmp_path)
    )

    registry.register(
        create_dataset("1.0")
    )

    registry.register(
        create_dataset("1.1")
    )

    registry.register(
        create_dataset("2.0")
    )

    versions = registry.list_versions(
        "llmops_eval"
    )

    assert versions == [
        "1.0",
        "1.1",
        "2.0",
    ]


def test_registry_returns_latest_version(
    tmp_path: Path,
):
    registry = DatasetRegistry(
        base_path=str(tmp_path)
    )

    registry.register(
        create_dataset("1.0")
    )

    registry.register(
        create_dataset("1.1")
    )

    registry.register(
        create_dataset("2.0")
    )

    assert registry.latest(
        "llmops_eval"
    ) == "2.0"


def test_latest_returns_none_for_unknown_dataset(
    tmp_path: Path,
):
    registry = DatasetRegistry(
        base_path=str(tmp_path)
    )

    assert registry.latest(
        "does_not_exist"
    ) is None