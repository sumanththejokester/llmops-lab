from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from uuid import uuid4

from sqlalchemy import select

from app.persistence.models import JobRow, OperationResultCaseRow
from app.persistence.models import OperationResultRow


class StaleResultOwner(RuntimeError):
    """The worker no longer owns the job being published."""


class SqlOperationResultRepository:
    """Application-owned result envelope; MLflow remains a tracking projection."""
    def __init__(self, database): self.database = database

    def save(self, operation_type: str, result: dict, *, job_id: str | None = None,
             attempt_number: int = 1, claim=None, case_results=None, request: dict | None = None):
        now = datetime.now(timezone.utc)
        result_id = _result_id(operation_type, result, job_id)
        request = request or result.get("request") or result.get("config") or {}
        model = result.get("model") if isinstance(result.get("model"), str) else {}
        row = OperationResultRow(
            result_id=result_id, operation_type=operation_type, job_id=job_id,
            tenant_id=result.get("tenant_id") or request.get("tenant_id"),
            status="cancelled" if result.get("cancelled") else ("failed" if result.get("error") else "succeeded"),
            dataset_name=result.get("dataset_name") or request.get("dataset_name"),
            dataset_version=result.get("dataset_version") or request.get("dataset_version"),
            dataset_hash=result.get("dataset_hash"),
            target_provider=result.get("provider") or (model.get("provider") if isinstance(model, dict) else None),
            target_model=result.get("model") if isinstance(result.get("model"), str) else (model.get("model") if isinstance(model, dict) else None),
            judge_provider=result.get("judge_provider"), judge_model=result.get("judge_model"),
            attacker_provider=result.get("attacker_provider"), attacker_model=result.get("attacker_model"),
            config_fingerprint=hashlib.sha256(json.dumps(request, sort_keys=True, default=str).encode()).hexdigest() if request else None,
            trace_id=result.get("trace_id"), metrics=_aggregate_metrics(result),
            failure_classification=result.get("failure_classification"), result_json=_bounded(result),
            started_at=now, ended_at=now,
        )
        with self.database.session() as session:
            if claim is not None:
                _assert_owner(session, claim)
            existing = session.get(OperationResultRow, result_id)
            if existing is None: session.add(row)
            else:
                existing.status, existing.result_json, existing.metrics, existing.failure_classification, existing.ended_at = row.status, row.result_json, row.metrics, row.failure_classification, now
            cases = list(case_results) if case_results is not None else list(_extract_case_results(result))
            for case in cases:
                case_id = _case_key(case)
                case_result_id = hashlib.sha256(f"{result_id}:{case_id}".encode()).hexdigest()[:96]
                case_row = session.get(OperationResultCaseRow, case_result_id)
                values = dict(
                    result_id=result_id, job_id=job_id, operation_type=operation_type,
                    case_id=case_id, status=_case_status(case), attempt_number=attempt_number,
                    target_provider=case.get("provider") or case.get("target_provider"),
                    target_model=case.get("model") or case.get("target_model"),
                    judge_provider=case.get("judge_provider"), judge_model=case.get("judge_model"),
                    attacker_provider=case.get("attacker_provider"), attacker_model=case.get("attacker_model"),
                    run_id=case.get("run_id"), trace_id=case.get("trace_id"),
                    metrics=_metrics(case),
                    failure_classification=case.get("failure_classification") or case.get("error_type"),
                    result_json=_bounded(case), started_at=now, ended_at=now,
                )
                if case_row is None:
                    session.add(OperationResultCaseRow(case_result_id=case_result_id, **values))
                else:
                    for key, value in values.items():
                        if key not in {"result_id", "job_id", "operation_type", "case_id", "started_at"}:
                            setattr(case_row, key, value)
                    case_row.ended_at = now
        return result_id

    def get(self, result_id: str):
        with self.database.session() as session:
            row = session.get(OperationResultRow, result_id)
            return None if row is None else _aggregate_dict(row, _case_rows(session, result_id))

    def get_by_job(self, job_id: str):
        with self.database.session() as session:
            rows = session.execute(select(OperationResultRow).where(OperationResultRow.job_id == job_id).order_by(OperationResultRow.started_at)).scalars().all()
            return [_aggregate_dict(row, _case_rows(session, row.result_id)) for row in rows]

    def list(self, *, operation_type: str | None = None, limit: int = 50, offset: int = 0):
        limit = max(1, min(limit, 200))
        with self.database.session() as session:
            query = select(OperationResultRow)
            count_query = select(OperationResultRow)
            if operation_type:
                query = query.where(OperationResultRow.operation_type == operation_type)
                count_query = count_query.where(OperationResultRow.operation_type == operation_type)
            rows = session.execute(query.order_by(OperationResultRow.started_at.desc()).offset(max(offset, 0)).limit(limit)).scalars().all()
            total = len(session.execute(count_query).scalars().all())
            return {"items": [_aggregate_dict(row, _case_rows(session, row.result_id)) for row in rows], "total": total, "limit": limit, "offset": max(offset, 0)}


def _metrics(result):
    keys = {"score", "aggregate_score", "passed", "latency_ms", "prompt_tokens", "completion_tokens", "total_tokens", "tokens_per_second", "success_rate", "attack_success_rate", "step_count", "tool_call_count", "evaluated_cases", "failed_cases"}
    return {key: value for key, value in result.items() if key in keys and isinstance(value, (int, float, bool, str, type(None)))}


def _aggregate_metrics(result):
    metrics = _metrics(result)
    cases = list(_extract_case_results(result))
    scores = [case.get("evaluation_score", case.get("score")) for case in cases]
    scores = [float(score) for score in scores if isinstance(score, (int, float))]
    passed = [case.get("passed") for case in cases if isinstance(case.get("passed"), bool)]
    if scores and "aggregate_score" not in metrics:
        metrics["aggregate_score"] = sum(scores) / len(scores)
    if passed and "pass_rate" not in metrics:
        metrics["pass_rate"] = sum(passed) / len(passed)
    return metrics


def _bounded(result):
    serialized = json.dumps(result, default=str)
    if len(serialized) > 500_000: return {"truncated": True, "sha256": hashlib.sha256(serialized.encode()).hexdigest()}
    return result


def _result_id(operation_type, result, job_id):
    if job_id:
        return hashlib.sha256(f"{job_id}:{operation_type}".encode()).hexdigest()[:64]
    return str(result.get("result_id") or result.get("evaluation_id") or result.get("benchmark_id") or result.get("experiment_id") or result.get("run_id") or uuid4().hex)


def _assert_owner(session, claim):
    row = session.get(JobRow, claim.job_id, with_for_update=True)
    if row is None or not (row.status == "running" and row.worker_id == claim.worker_id and row.ownership_token == claim.ownership_token and row.ownership_generation == claim.ownership_generation):
        raise StaleResultOwner(f"Worker no longer owns job {claim.job_id}.")


def _extract_case_results(value):
    if isinstance(value, dict):
        for key, item in value.items():
            if key in {"results", "cases", "failures"} and isinstance(item, list):
                for candidate in item:
                    if isinstance(candidate, dict) and (candidate.get("case_id") or candidate.get("attack_id")):
                        yield candidate
                    yield from _extract_case_results(candidate)
            else:
                yield from _extract_case_results(item)
    elif isinstance(value, list):
        for item in value:
            yield from _extract_case_results(item)


def _case_key(case):
    raw = str(case.get("case_id") or case.get("attack_id"))
    provider, model = case.get("provider"), case.get("model")
    return f"{provider}/{model}:{raw}" if provider or model else raw


def _case_status(case):
    return str(case.get("status") or ("failed" if case.get("error") or case.get("failure_reason") else "completed"))


def _case_rows(session, result_id):
    rows = session.execute(select(OperationResultCaseRow).where(OperationResultCaseRow.result_id == result_id).order_by(OperationResultCaseRow.case_id)).scalars().all()
    return [{**(row.result_json or {}), "case_id": row.case_id, "status": row.status, "attempt_number": row.attempt_number, "run_id": row.run_id, "trace_id": row.trace_id, "failure_classification": row.failure_classification} for row in rows]


def _aggregate_dict(row, cases):
    return {"result_id": row.result_id, "tenant_id": row.tenant_id, "operation_type": row.operation_type, "job_id": row.job_id, "status": row.status, "dataset_name": row.dataset_name, "dataset_version": row.dataset_version, "dataset_hash": row.dataset_hash, "target_provider": row.target_provider, "target_model": row.target_model, "judge_provider": row.judge_provider, "judge_model": row.judge_model, "attacker_provider": row.attacker_provider, "attacker_model": row.attacker_model, "config_fingerprint": row.config_fingerprint, "trace_id": row.trace_id, "metrics": row.metrics, "failure_classification": row.failure_classification, "result": row.result_json, "cases": cases, "started_at": row.started_at.isoformat(), "ended_at": row.ended_at.isoformat() if row.ended_at else None}
