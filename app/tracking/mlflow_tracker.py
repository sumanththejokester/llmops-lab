import mlflow

from app.tracking.base import ExperimentTracker
from app.tracking.models import ExperimentRecord


class MLflowExperimentTracker(ExperimentTracker):
    def __init__(
        self,
        tracking_uri: str | None = None,
        experiment_name: str = "llmops-lab",
    ):
        if tracking_uri is not None:
            mlflow.set_tracking_uri(tracking_uri)

        self.experiment_name = experiment_name

        mlflow.set_experiment(experiment_name)

        self._experiments: dict[str, ExperimentRecord] = {}

    def start_experiment(
        self,
        name: str,
        experiment_type: str,
        **kwargs,
    ) -> ExperimentRecord:
        with mlflow.start_run(run_name=name) as run:
            experiment_id = run.info.run_id

        record = ExperimentRecord(
            experiment_id=experiment_id,
            name=name,
            experiment_type=experiment_type,
            model=kwargs.get("model"),
            provider=kwargs.get("provider"),
            dataset_id=kwargs.get("dataset_id"),
            dataset_version=kwargs.get("dataset_version"),
        )

        self._experiments[experiment_id] = record

        return record

    def log_parameters(
        self,
        experiment_id: str,
        parameters: dict,
    ) -> None:
        record = self._get_experiment(experiment_id)

        mlflow.start_run(
            run_id=experiment_id,
        )

        try:
            mlflow.log_params(parameters)
        finally:
            mlflow.end_run()

        record.parameters.update(parameters)

    def log_metrics(
        self,
        experiment_id: str,
        metrics: dict[str, float],
    ) -> None:
        record = self._get_experiment(experiment_id)

        mlflow.start_run(
            run_id=experiment_id,
        )

        try:
            mlflow.log_metrics(metrics)
        finally:
            mlflow.end_run()

        record.metrics.update(metrics)

    def log_artifact(
        self,
        experiment_id: str,
        artifact_path: str,
    ) -> None:
        record = self._get_experiment(experiment_id)

        mlflow.start_run(
            run_id=experiment_id,
        )

        try:
            mlflow.log_artifact(artifact_path)
        finally:
            mlflow.end_run()

        if artifact_path not in record.artifacts:
            record.artifacts.append(artifact_path)

    def finish_experiment(
        self,
        experiment_id: str,
        status: str = "success",
    ) -> ExperimentRecord:
        record = self._get_experiment(experiment_id)

        mlflow.start_run(
            run_id=experiment_id,
        )

        try:
            mlflow.set_tag(
                "llmops_status",
                status,
            )
        finally:
            mlflow.end_run()

        record.finish(status=status)

        return record

    def get_experiment(
        self,
        experiment_id: str,
    ) -> ExperimentRecord:
        return self._get_experiment(experiment_id)

    def list_experiments(
        self,
        experiment_type: str | None = None,
    ) -> list[ExperimentRecord]:
        experiments = list(
            self._experiments.values()
        )

        if experiment_type is not None:
            experiments = [
                experiment
                for experiment in experiments
                if experiment.experiment_type
                == experiment_type
            ]

        return experiments

    def _get_experiment(
        self,
        experiment_id: str,
    ) -> ExperimentRecord:
        if experiment_id not in self._experiments:
            raise KeyError(
                f"Unknown experiment: {experiment_id}"
            )

        return self._experiments[experiment_id]