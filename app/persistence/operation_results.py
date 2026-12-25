from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from uuid import uuid4

from app.persistence.models import OperationResultRow


class SqlOperationResultRepository:
    """Application-owned result envelope; MLflow remains a tracking projection."""
    def __init__(self, database): self.database = database

    def save(self, operation_type: str, result: dict, *, job_id: str | None = None):
        now = datetime.now(timezone.utc)
        result_id = str(result.get("result_id") or result.get("evaluation_id") or result.get("benchmark_id") or result.get("experiment_id") or result.get("run_id") or uuid4().hex)
        request = result.get("request") or result.get("config") or {}
        model = result.get("model") if isinstance(result.get("model"), str) else {}
        row = OperationResultRow(
            result_id=result_id, operation_type=operation_type, job_id=job_id,
            status="failed" if result.get("error") else "succeeded",
            dataset_name=result.get("dataset_name") or request.get("dataset_name"),
            dataset_version=result.get("dataset_version") or request.get("dataset_version"),
            dataset_hash=result.get("dataset_hash"),
            target_provider=result.get("provider") or (model.get("provider") if isinstance(model, dict) else None),
            target_model=result.get("model") if isinstance(result.get("model"), str) else (model.get("model") if isinstance(model, dict) else None),
            judge_provider=result.get("judge_provider"), judge_model=result.get("judge_model"),
            attacker_provider=result.get("attacker_provider"), attacker_model=result.get("attacker_model"),
            config_fingerprint=hashlib.sha256(json.dumps(request, sort_keys=True, default=str).encode()).hexdigest() if request else None,
            trace_id=result.get("trace_id"), metrics=_metrics(result),
            failure_classification=result.get("failure_classification"), result_json=_bounded(result),
            started_at=now, ended_at=now,
        )
        with self.database.session() as session:
            existing = session.get(OperationResultRow, result_id)
            if existing is None: session.add(row)
            else:
                existing.status, existing.result_json, existing.ended_at = row.status, row.result_json, now
        return result_id


def _metrics(result):
    keys = {"score", "aggregate_score", "passed", "latency_ms", "prompt_tokens", "completion_tokens", "success_rate", "attack_success_rate", "step_count", "tool_call_count"}
    return {key: value for key, value in result.items() if key in keys and isinstance(value, (int, float, bool, str, type(None)))}


def _bounded(result):
    serialized = json.dumps(result, default=str)
    if len(serialized) > 500_000: return {"truncated": True, "sha256": hashlib.sha256(serialized.encode()).hexdigest()}
    return result
