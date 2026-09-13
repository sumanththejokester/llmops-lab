from app.datasets.dataset import Dataset
from app.datasets.models import DatasetExample
from app.datasets.serialization import (
    dataset_from_dict,
    dataset_hash,
    dataset_to_dict,
    dataset_to_json,
)


def create_dataset() -> Dataset:
    dataset = Dataset(
        name="llmops_eval",
        version="1.0",
        description="LLMOps evaluation dataset",
    )

    dataset.add_example(
        DatasetExample(
            input="What is LLMOps?",
            expected_output=(
                "LLMOps operationalizes LLM applications."
            ),
            metadata={
                "category": "conceptual",
            },
            tags=[
                "llmops",
            ],
        )
    )

    return dataset


def test_dataset_to_dict():
    dataset = create_dataset()

    data = dataset_to_dict(dataset)

    assert data["name"] == "llmops_eval"
    assert data["version"] == "1.0"
    assert len(data["examples"]) == 1
    assert (
        data["examples"][0]["input"]
        == "What is LLMOps?"
    )


def test_dataset_to_json_is_deterministic():
    dataset = create_dataset()

    first = dataset_to_json(dataset)
    second = dataset_to_json(dataset)

    assert first == second


def test_dataset_hash_is_deterministic():
    dataset = create_dataset()

    first = dataset_hash(dataset)
    second = dataset_hash(dataset)

    assert first == second
    assert len(first) == 64


def test_dataset_hash_changes_when_content_changes():
    dataset = create_dataset()

    original_hash = dataset_hash(dataset)

    dataset.examples[0].input = (
        "What is LLMOps in production?"
    )

    new_hash = dataset_hash(dataset)

    assert original_hash != new_hash
    
def test_dataset_from_dict_round_trip():
    dataset = create_dataset()

    data = dataset_to_dict(dataset)
    restored = dataset_from_dict(data)

    assert restored.name == dataset.name
    assert restored.version == dataset.version
    assert restored.description == dataset.description
    assert restored.metadata == dataset.metadata

    assert len(restored.examples) == 1

    example = restored.examples[0]

    assert example.input == (
        "What is LLMOps?"
    )
    assert example.expected_output == (
        "LLMOps operationalizes LLM applications."
    )
    assert example.metadata == {
        "category": "conceptual",
    }
    assert example.tags == [
        "llmops",
    ]