from pathlib import Path

from app.datasets.dataset import Dataset
from app.datasets.models import DatasetExample
from app.datasets.storage import DatasetStorage


def test_dataset_can_be_saved(
    tmp_path: Path,
):
    dataset = Dataset(
        name="llmops_eval",
        version="1.0",
    )

    dataset.add_example(
        DatasetExample(
            input="What is LLMOps?"
        )
    )

    storage = DatasetStorage(
        base_path=str(tmp_path)
    )

    path = storage.save(dataset)

    assert path.exists()
    assert path.name == (
        "llmops_eval_v1.0.json"
    )


def test_saved_dataset_contains_examples(
    tmp_path: Path,
):
    dataset = Dataset(
        name="llmops_eval",
        version="1.0",
    )

    dataset.add_example(
        DatasetExample(
            input="Question",
            expected_output="Answer",
        )
    )

    storage = DatasetStorage(
        base_path=str(tmp_path)
    )

    path = storage.save(dataset)

    content = path.read_text(
        encoding="utf-8"
    )

    assert '"name": "llmops_eval"' in content
    assert '"version": "1.0"' in content
    assert '"input": "Question"' in content
    assert '"expected_output": "Answer"' in content
    
def test_dataset_can_be_loaded(
    tmp_path: Path,
):
    dataset = Dataset(
        name="llmops_eval",
        version="1.0",
        description="Evaluation dataset",
        metadata={
            "source": "test",
        },
    )

    dataset.add_example(
        DatasetExample(
            input="What is LLMOps?",
            expected_output="LLMOps operationalizes LLM applications.",
            metadata={
                "category": "conceptual",
            },
            tags=[
                "llmops",
            ],
        )
    )

    storage = DatasetStorage(
        base_path=str(tmp_path)
    )

    storage.save(dataset)

    loaded = storage.load(
        name="llmops_eval",
        version="1.0",
    )

    assert loaded.name == dataset.name
    assert loaded.version == dataset.version
    assert loaded.description == dataset.description
    assert loaded.metadata == dataset.metadata

    assert loaded.size == 1

    example = loaded.examples[0]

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


def test_loading_missing_dataset_raises_error(
    tmp_path: Path,
):
    storage = DatasetStorage(
        base_path=str(tmp_path)
    )

    try:
        storage.load(
            name="missing_dataset",
            version="1.0",
        )
        assert False, "Expected FileNotFoundError"
    except FileNotFoundError as error:
        assert "missing_dataset" in str(error)
        assert "1.0" in str(error)


def test_loaded_dataset_preserves_multiple_examples(
    tmp_path: Path,
):
    dataset = Dataset(
        name="multi_case",
        version="2.0",
    )

    dataset.add_example(
        DatasetExample(
            input="Question 1",
            expected_output="Answer 1",
        )
    )

    dataset.add_example(
        DatasetExample(
            input="Question 2",
            expected_output="Answer 2",
        )
    )

    storage = DatasetStorage(
        base_path=str(tmp_path)
    )

    storage.save(dataset)

    loaded = storage.load(
        name="multi_case",
        version="2.0",
    )

    assert loaded.size == 2
    assert loaded.examples[0].input == "Question 1"
    assert loaded.examples[0].expected_output == "Answer 1"
    assert loaded.examples[1].input == "Question 2"
    assert loaded.examples[1].expected_output == "Answer 2"