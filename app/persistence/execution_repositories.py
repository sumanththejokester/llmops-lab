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
                metadata = dict(step.get("metadata") or {})
                if call.get("call_id"):
                    metadata["tool_call_id"] = call["call_id"]
                session.add(AgentStepRow(execution_id=execution_id, step_number=int(step.get("step_number", 0)), tool_name=call.get("tool_name"), tool_arguments=call.get("arguments") or {}, tool_output=output, status="failed" if step.get("error") else "completed", error=step.get("error"), started_at=_parse_dt(step.get("started_at")) or now, ended_at=_parse_dt(step.get("ended_at")), metadata_json=metadata))

    def get(self, execution_id: str) -> dict[str, Any] | None:
        with self.database.session() as session:
            row = session.get(AgentExecutionRow, execution_id)
            if row is None:
                return None
            steps = session.execute(
                select(AgentStepRow).where(AgentStepRow.execution_id == execution_id).order_by(AgentStepRow.step_number)
            ).scalars().all()
            return {
                "run_id": row.execution_id, "job_id": row.job_id, "trace_id": row.trace_id,
                "input_text": row.input_text, "provider": row.provider, "model": row.model,
                "status": row.status, "success": row.status == "succeeded",
                "output": row.final_output, "error": row.error,
                "started_at": row.started_at.isoformat(),
                "ended_at": row.ended_at.isoformat() if row.ended_at else None,
                "metadata": row.metadata_json or {},
                "steps": [self._step_dict(step) for step in steps],
            }

    def list(self, *, limit: int = 50, offset: int = 0) -> dict[str, Any]:
        limit = max(1, min(limit, 200))
        with self.database.session() as session:
            rows = session.execute(select(AgentExecutionRow).order_by(AgentExecutionRow.started_at.desc()).offset(offset).limit(limit)).scalars().all()
            total = session.query(AgentExecutionRow).count()
            items = []
            for row in rows:
                steps = session.execute(select(AgentStepRow).where(AgentStepRow.execution_id == row.execution_id).order_by(AgentStepRow.step_number)).scalars().all()
                items.append({"run_id": row.execution_id, "job_id": row.job_id, "trace_id": row.trace_id, "input_text": row.input_text, "provider": row.provider, "model": row.model, "status": row.status, "success": row.status == "succeeded", "output": row.final_output, "error": row.error, "started_at": row.started_at.isoformat(), "ended_at": row.ended_at.isoformat() if row.ended_at else None, "metadata": row.metadata_json or {}, "steps": [self._step_dict(step) for step in steps]})
            return {"items": items, "total": total, "limit": limit, "offset": offset}

    @staticmethod
    def _step_dict(step: AgentStepRow) -> dict[str, Any]:
        return {
            "step_number": step.step_number, "tool_name": step.tool_name,
            "tool_arguments": step.tool_arguments or {}, "tool_output": step.tool_output,
            "status": step.status, "error": step.error,
            "started_at": step.started_at.isoformat(),
            "ended_at": step.ended_at.isoformat() if step.ended_at else None,
            "metadata": step.metadata_json or {},
        }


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

    def identity(self, value: dict[str, Any]) -> str:
        return self.fingerprint(value)

    def get_latest(self, job_id: str, operation_type: str, case_id: str):
        with self.database.session() as session:
            row = session.execute(select(CaseCheckpointRow).where(CaseCheckpointRow.job_id == job_id, CaseCheckpointRow.operation_type == operation_type, CaseCheckpointRow.case_id == case_id).order_by(CaseCheckpointRow.checkpoint_id.desc())).scalars().first()
            return row.result if row is not None else None

    def put_latest(self, job_id: str, operation_type: str, case_id: str, identity: dict[str, Any], result: dict[str, Any], attempt_number: int, *, claim=None) -> None:
        fingerprint = self.fingerprint(identity)
        with self.database.session() as session:
            if claim is not None:
                from app.persistence.operation_results import _assert_owner
                _assert_owner(session, claim)
            row = session.execute(select(CaseCheckpointRow).where(CaseCheckpointRow.job_id == job_id, CaseCheckpointRow.operation_type == operation_type, CaseCheckpointRow.case_id == case_id, CaseCheckpointRow.identity_fingerprint == fingerprint)).scalars().first()
            if row is None:
                session.add(CaseCheckpointRow(job_id=job_id, operation_type=operation_type, case_id=case_id, identity_fingerprint=fingerprint, result=result, attempt_number=attempt_number, created_at=datetime.now(timezone.utc)))
            else:
                row.result = result
                row.attempt_number = attempt_number
                row.created_at = datetime.now(timezone.utc)


def _parse_dt(value):
    if not value: return None
    if isinstance(value, datetime): return value
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
