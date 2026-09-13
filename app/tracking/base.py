from abc import ABC, abstractmethod

from app.tracking.models import ExperimentRecord


class ExperimentTracker(ABC):

    @abstractmethod
    def start_experiment(
        self,
        name: str,
        experiment_type: str,
        **kwargs,
    ) -> ExperimentRecord:
        raise NotImplementedError

    @abstractmethod
    def log_parameters(
        self,
        experiment_id: str,
        parameters: dict,
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    def log_metrics(
        self,
        experiment_id: str,
        metrics: dict[str, float],
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    def log_artifact(
        self,
        experiment_id: str,
        artifact_path: str,
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    def finish_experiment(
        self,
        experiment_id: str,
        status: str = "success",
    ) -> ExperimentRecord:
        raise NotImplementedError

    @abstractmethod
    def get_experiment(
        self,
        experiment_id: str,
    ) -> ExperimentRecord:
        raise NotImplementedError

    @abstractmethod
    def list_experiments(
        self,
        experiment_type: str | None = None,
    ) -> list[ExperimentRecord]:
        raise NotImplementedError