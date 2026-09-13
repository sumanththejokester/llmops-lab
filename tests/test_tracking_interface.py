import pytest

from app.tracking.base import ExperimentTracker
from app.tracking.local import LocalExperimentTracker
from app.tracking.mlflow_tracker import MLflowExperimentTracker


@pytest.mark.parametrize(
    "tracker_factory",
    [
        lambda path: LocalExperimentTracker(
            log_path=str(path)
        ),
        lambda path: MLflowExperimentTracker(
            experiment_name="llmops-interface-test"
        ),
    ],
)
def test_trackers_implement_experiment_tracker(
    tracker_factory,
    tmp_path,
):
    tracker = tracker_factory(
        tmp_path / "tracking.jsonl"
    )

    assert isinstance(
        tracker,
        ExperimentTracker,
    )


@pytest.mark.parametrize(
    "tracker_factory",
    [
        lambda path: LocalExperimentTracker(
            log_path=str(path)
        ),
        lambda path: MLflowExperimentTracker(
            experiment_name="llmops-interface-test"
        ),
    ],
)
def test_tracker_lifecycle_is_consistent(
    tracker_factory,
    tmp_path,
):
    tracker = tracker_factory(
        tmp_path / "tracking.jsonl"
    )

    experiment = tracker.start_experiment(
        name="interface-test",
        experiment_type="benchmark",
        model="qwen3:4b",
        provider="ollama",
    )

    tracker.log_parameters(
        experiment.experiment_id,
        {"temperature": 0.0},
    )

    tracker.log_metrics(
        experiment.experiment_id,
        {"score": 0.95},
    )

    finished = tracker.finish_experiment(
        experiment.experiment_id,
        status="success",
    )

    assert finished.experiment_id == experiment.experiment_id
    assert finished.status == "success"
    assert finished.parameters["temperature"] == 0.0
    assert finished.metrics["score"] == 0.95
    assert finished.ended_at is not None