import hashlib
import json
from dataclasses import asdict

from app.datasets.dataset import Dataset


def dataset_to_dict(
    dataset: Dataset,
) -> dict:
    return {
        "name": dataset.name,
        "version": dataset.version,
        "description": dataset.description,
        "metadata": dataset.metadata,
        "examples": [
            asdict(example)
            for example in dataset.examples
        ],
    }


def dataset_to_json(
    dataset: Dataset,
) -> str:
    data = dataset_to_dict(dataset)

    return json.dumps(
        data,
        ensure_ascii=False,
        sort_keys=True,
        indent=2,
    )


def dataset_hash(
    dataset: Dataset,
) -> str:
    content = dataset_to_json(dataset)

    return hashlib.sha256(
        content.encode("utf-8")
    ).hexdigest()