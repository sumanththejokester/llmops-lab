from app.datasets.dataset import Dataset
from app.datasets.models import DatasetExample


def test_dataset_starts_empty():
    dataset = Dataset(
        name="llmops_eval",
        version="1.0",
    )

    assert dataset.name == "llmops_eval"
    assert dataset.version == "1.0"
    assert dataset.size == 0


def test_dataset_can_add_example():
    dataset = Dataset(
        name="llmops_eval",
        version="1.0",
    )

    example = DatasetExample(
        input="What is LLMOps?",
        expected_output=(
            "LLMOps operationalizes LLM applications."
        ),
        tags=[
            "llmops",
            "basic",
        ],
    )

    dataset.add_example(example)

    assert dataset.size == 1
    assert dataset.examples[0].input == (
        "What is LLMOps?"
    )
    assert dataset.examples[0].expected_output == (
        "LLMOps operationalizes LLM applications."
    )


def test_dataset_example_metadata():
    example = DatasetExample(
        input="Explain latency.",
        metadata={
            "category": "performance",
            "difficulty": "easy",
        },
    )

    assert example.metadata["category"] == (
        "performance"
    )
    assert example.metadata["difficulty"] == (
        "easy"
    )


def test_dataset_supports_multiple_examples():
    dataset = Dataset(
        name="llmops_eval",
        version="1.0",
    )

    dataset.add_example(
        DatasetExample(
            input="Question 1"
        )
    )

    dataset.add_example(
        DatasetExample(
            input="Question 2"
        )
    )

    dataset.add_example(
        DatasetExample(
            input="Question 3"
        )
    )

    assert dataset.size == 3