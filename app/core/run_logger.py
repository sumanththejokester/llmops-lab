import json
from pathlib import Path

from app.core.run import RunRecord


class RunLogger:

    def __init__(self, log_path: str):
        self.log_path = Path(log_path)

        self.log_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

    def log(self, run: RunRecord) -> None:
        with self.log_path.open(
            "a",
            encoding="utf-8",
        ) as file:
            file.write(
                json.dumps(
                    run.to_dict(),
                    ensure_ascii=False,
                )
                + "\n"
            )


class SqlRunLogger:
    """Durable operational run metadata adapter; prompt content is policy-controlled."""

    def __init__(self, database):
        self.database = database

    def log(self, run: RunRecord) -> None:
        from app.persistence.models import RunRow

        result = run.result
        with self.database.session() as session:
            row = session.get(RunRow, run.run_id)
            if row is None:
                row = RunRow(run_id=run.run_id, trace_id=run.trace_id, started_at=run.started_at, status=run.status)
                session.add(row)
            row.status = run.status
            row.error = run.error
            row.prompt = run.prompt
            row.provider = getattr(result, "provider", None)
            row.requested_model = getattr(result, "requested_model", None) or getattr(result, "model", None)
            row.actual_model = getattr(result, "actual_model", None) or getattr(result, "model", None)
            row.ended_at = getattr(result, "timestamp", None)
            payload = run.to_dict()
            row.metadata_json = {"result": payload.get("result") or {}, **(run.metadata or {})}
            trace = (run.metadata or {}).get("trace")
            if isinstance(trace, dict):
                from app.persistence.trace_repository import SqlTraceRepository
                SqlTraceRepository.save_in_session(session, trace, run_id=run.run_id)
