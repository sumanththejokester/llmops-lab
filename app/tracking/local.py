import json
import uuid
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from app.tracking.base import ExperimentTracker
from app.tracking.models import ExperimentRecord


class LocalExperimentTracker(ExperimentTracker):
    def __init__(
        self,
        log_path: str = "data/experiments/tracking.jsonl",
    ):
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

        self._experiments: dict[str, ExperimentRecord] = {}

        self._load_existing_experiments()

    def start_experiment(
        self,
        name: str,
        experiment_type: str,
        **kwargs,
    ) -> ExperimentRecord:
        experiment_id = kwargs.pop("experiment_id", None)

        if not experiment_id:
            experiment_id = str(uuid.uuid4())

        record = ExperimentRecord(
            experiment_id=experiment_id,
            name=name,
            experiment_type=experiment_type,
            **kwargs,
        )

        self._experiments[experiment_id] = record
        self._persist(record)

        return record

    def log_parameters(
        self,
        experiment_id: str,
        parameters: dict,
    ) -> None:
        record = self._get_experiment(experiment_id)

        record.parameters.update(parameters)

        self._persist(record)

    def log_metrics(
        self,
        experiment_id: str,
        metrics: dict[str, float],
    ) -> None:
        record = self._get_experiment(experiment_id)

        record.metrics.update(metrics)

        self._persist(record)

    def log_artifact(
        self,
        experiment_id: str,
        artifact_path: str,
    ) -> None:
        record = self._get_experiment(experiment_id)

        if artifact_path not in record.artifacts:
            record.artifacts.append(artifact_path)

        self._persist(record)

    def finish_experiment(
        self,
        experiment_id: str,
        status: str = "success",
    ) -> ExperimentRecord:
        record = self._get_experiment(experiment_id)

        record.finish(status=status)

        self._persist(record)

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
        experiments = list(self._experiments.values())

        if experiment_type is not None:
            experiments = [
                experiment
                for experiment in experiments
                if experiment.experiment_type == experiment_type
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

    def _persist(
        self,
        record: ExperimentRecord,
    ) -> None:
        data = asdict(record)

        data["started_at"] = record.started_at.isoformat()

        if record.ended_at is not None:
            data["ended_at"] = record.ended_at.isoformat()

        with self.log_path.open(
            "a",
            encoding="utf-8",
        ) as file:
            file.write(
                json.dumps(
                    data,
                    ensure_ascii=False,
                )
                + "\n"
            )

    def _load_existing_experiments(self) -> None:
        if not self.log_path.exists():
            return

        with self.log_path.open(
            "r",
            encoding="utf-8",
        ) as file:
            for line in file:
                line = line.strip()

                if not line:
                    continue

                data = json.loads(line)

                data["started_at"] = datetime.fromisoformat(
                    data["started_at"]
                )

                if data.get("ended_at") is not None:
                    data["ended_at"] = datetime.fromisoformat(
                        data["ended_at"]
                    )

                record = ExperimentRecord(**data)

                # JSONL contains snapshots.
                # The latest snapshot wins.
                self._experiments[
                    record.experiment_id
                ] = record