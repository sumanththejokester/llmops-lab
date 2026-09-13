import hashlib
import json
from dataclasses import asdict

from app.datasets.dataset import Dataset
from app.datasets.models import DatasetExample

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
    
def dataset_from_dict(
    data: dict,
) -> Dataset:
    return Dataset(
        name=data["name"],
        version=data["version"],
        description=data.get("description"),
        metadata=data.get("metadata", {}),
        examples=[
            DatasetExample(
                input=example["input"],
                expected_output=example.get("expected_output"),
                metadata=example.get("metadata", {}),
                tags=example.get("tags", []),
            )
            for example in data.get("examples", [])
        ],
    )