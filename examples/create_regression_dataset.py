from app.datasets.dataset import Dataset
from app.datasets.models import DatasetExample
from app.datasets.registry import DatasetRegistry


def main() -> None:
    dataset = Dataset(
        name="regression_smoke",
        version="1.0",
        description=(
            "Small deterministic regression dataset "
            "for local end-to-end validation."
        ),
    )

    dataset.add_example(
        DatasetExample(
            input="What is the capital of France?",
            expected_output="Paris",
            metadata={
                "category": "factual",
            },
            tags=[
                "smoke",
                "factual",
            ],
        )
    )

    registry = DatasetRegistry(
        base_path="data/datasets"
    )

    dataset_hash = registry.register(
        dataset
    )

    print(
        f"Registered dataset "
        f"'{dataset.name}' "
        f"version '{dataset.version}'."
    )
    print(
        f"Examples: {dataset.size}"
    )
    print(
        f"Hash: {dataset_hash}"
    )


if __name__ == "__main__":
    main()