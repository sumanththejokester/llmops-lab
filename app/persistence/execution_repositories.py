from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from typing import Any

from sqlalchemy import select

from app.persistence.models import AgentExecutionRow, AgentStepRow, CaseCheckpointRow


class SqlAgentTrajectoryRepository:
    def __init__(self, database): self.database = database

    def save(self, result: dict[str, Any], *, job_id: str | None = None, claim=None) -> None:
        execution_id = result.get("run_id") or result.get("metadata", {}).get("agent_run_id")
        if not execution_id: raise ValueError("agent result requires run_id")
        now = datetime.now(timezone.utc)
        with self.database.session() as session:
            if claim is not None:
                from app.persistence.operation_results import _assert_owner
                _assert_owner(session, claim)
            row = session.get(AgentExecutionRow, execution_id)
            if row is None:
                row = AgentExecutionRow(execution_id=execution_id, job_id=job_id, trace_id=result.get("trace_id"), input_text=str(result.get("input_text", "")), started_at=now)
                session.add(row)
            row.job_id = job_id or row.job_id
            row.trace_id = result.get("trace_id") or row.trace_id
            row.provider, row.model = result.get("provider"), result.get("model")
            row.status = "succeeded" if result.get("success") else "failed"
            row.final_output, row.error, row.ended_at = result.get("output"), result.get("error"), now
            row.metadata_json = result.get("metadata") or {}
            for step in result.get("steps", []):
                existing = session.scalar(select(AgentStepRow).where(AgentStepRow.execution_id == execution_id, AgentStepRow.step_number == step.get("step_number")))
                if existing: continue
                call = step.get("tool_call") or {}
                output = step.get("tool_output")
                if output is not None: output = str(output)[:10000]
                session.add(AgentStepRow(execution_id=execution_id, step_number=int(step.get("step_number", 0)), tool_name=call.get("tool_name"), tool_arguments=call.get("arguments") or {}, tool_output=output, status="failed" if step.get("error") else "completed", error=step.get("error"), started_at=_parse_dt(step.get("started_at")) or now, ended_at=_parse_dt(step.get("ended_at")), metadata_json=step.get("metadata") or {}))


class SqlCaseCheckpointRepository:
    def __init__(self, database): self.database = database

    @staticmethod
    def fingerprint(identity: dict[str, Any]) -> str:
        return hashlib.sha256(json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

    def get_compatible(self, job_id: str, operation_type: str, case_id: str, identity: dict[str, Any]):
        fingerprint = self.fingerprint(identity)
        with self.database.session() as session:
            row = session.scalar(select(CaseCheckpointRow).where(CaseCheckpointRow.job_id == job_id, CaseCheckpointRow.operation_type == operation_type, CaseCheckpointRow.case_id == case_id, CaseCheckpointRow.identity_fingerprint == fingerprint))
            return None if row is None else row.result

    def put(self, job_id: str, operation_type: str, case_id: str, identity: dict[str, Any], result: dict[str, Any], attempt_number: int) -> None:
        fingerprint = self.fingerprint(identity)
        with self.database.session() as session:
            row = session.scalar(select(CaseCheckpointRow).where(CaseCheckpointRow.job_id == job_id, CaseCheckpointRow.operation_type == operation_type, CaseCheckpointRow.case_id == case_id, CaseCheckpointRow.identity_fingerprint == fingerprint))
            if row is None:
                session.add(CaseCheckpointRow(job_id=job_id, operation_type=operation_type, case_id=case_id, identity_fingerprint=fingerprint, result=result, attempt_number=attempt_number, created_at=datetime.now(timezone.utc)))


def _parse_dt(value):
    if not value: return None
    if isinstance(value, datetime): return value
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
