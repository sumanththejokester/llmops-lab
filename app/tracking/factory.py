from app.tracking.base import ExperimentTracker
from app.tracking.local import LocalExperimentTracker
from app.tracking.mlflow_tracker import MLflowExperimentTracker


def create_experiment_tracker(
    backend: str = "local",
    **kwargs,
) -> ExperimentTracker:
    backend = backend.lower().strip()

    if backend == "local":
        return LocalExperimentTracker(
            **kwargs
        )

    if backend == "mlflow":
        return MLflowExperimentTracker(
            **kwargs
        )

    raise ValueError(
        f"Unsupported experiment tracker backend: {backend}"
    )