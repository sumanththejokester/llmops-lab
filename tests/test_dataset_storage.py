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