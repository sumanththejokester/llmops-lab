import pytest

from app.tracking.factory import (
    create_experiment_tracker,
)
from app.tracking.local import LocalExperimentTracker
from app.tracking.mlflow_tracker import (
    MLflowExperimentTracker,
)


def test_create_local_tracker(tmp_path):
    tracker = create_experiment_tracker(
        "local",
        log_path=str(
            tmp_path / "tracking.jsonl"
        ),
    )

    assert isinstance(
        tracker,
        LocalExperimentTracker,
    )


def test_create_mlflow_tracker():
    tracker = create_experiment_tracker(
        "mlflow",
        experiment_name="llmops-factory-test",
    )

    assert isinstance(
        tracker,
        MLflowExperimentTracker,
    )


def test_default_backend_is_local(tmp_path):
    tracker = create_experiment_tracker(
        log_path=str(
            tmp_path / "tracking.jsonl"
        ),
    )

    assert isinstance(
        tracker,
        LocalExperimentTracker,
    )


def test_unsupported_backend_raises():
    with pytest.raises(ValueError, match="Unsupported"):
        create_experiment_tracker(
            "unknown"
        )