from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.dashboard.data import load_runs, normalize_run
from app.core.config import settings
from app.security.auth import Principal, current_principal

router = APIRouter(prefix="/api/v1", tags=["observability"])


@router.get("/runs")
def list_runs(
    request: Request,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    principal: Principal = Depends(current_principal),
):
    records = _persistent_runs(request) if settings.persistence_backend == "postgresql" else [normalize_run(run) for run in load_runs()]
    if principal.auth_type != "development":
        records = [item for item in records if item.get("tenant_id") == principal.tenant_id]
    page = records[offset : offset + limit]
    return {
        "items": page,
        "total": len(records),
        "limit": limit,
        "offset": offset,
    }


@router.get("/runs/{run_id}")
def get_run(run_id: str, request: Request, principal: Principal = Depends(current_principal)):
    records = _persistent_runs(request) if settings.persistence_backend == "postgresql" else [normalize_run(run) for run in load_runs()]
    for record in records:
        if record["run_id"] == run_id and (principal.auth_type == "development" or record.get("tenant_id") == principal.tenant_id):
            return record
    raise HTTPException(status_code=404, detail=f"Run not found: {run_id}")


@router.get("/traces/{trace_id}")
def get_trace(trace_id: str, request: Request, principal: Principal = Depends(current_principal)):
    records = _persistent_runs(request) if settings.persistence_backend == "postgresql" else [normalize_run(run) for run in load_runs()]
    for record in records:
        if record["trace_id"] == trace_id and (principal.auth_type == "development" or record.get("tenant_id") == principal.tenant_id):
            return {
                "trace_id": trace_id,
                "run_id": record["run_id"],
                "trace": record["trace"],
                "status": record["status"],
            }
    raise HTTPException(
        status_code=404,
        detail=f"Trace not found: {trace_id}",
    )


@router.get("/metrics/summary")
def metrics_summary():
    records = [normalize_run(run) for run in load_runs()]
    successes = sum(record["status"] == "success" for record in records)
    latencies = [
        record["latency_ms"]
        for record in records
        if record["latency_ms"] is not None
    ]
    return {
        "total_runs": len(records),
        "successful_runs": successes,
        "failed_runs": len(records) - successes,
        "success_rate": successes / len(records) if records else 0.0,
        "average_latency_ms": (
            sum(latencies) / len(latencies) if latencies else None
        ),
    }


def _persistent_runs(request: Request):
    from sqlalchemy import select
    from app.persistence.models import RunRow, TraceEventRow, TraceRow, TraceSpanRow
    database = getattr(getattr(request.app.state, "container", None), "database", None)
    if database is None:
        return []
    with database.session() as session:
        rows = session.execute(select(RunRow).order_by(RunRow.started_at.desc())).scalars().all()
        items = []
        for row in rows:
            trace = session.get(TraceRow, row.trace_id)
            trace_data = None
            if trace:
                spans = session.execute(select(TraceSpanRow).where(TraceSpanRow.trace_id == row.trace_id).order_by(TraceSpanRow.started_at)).scalars().all()
                events = session.execute(select(TraceEventRow).where(TraceEventRow.trace_id == row.trace_id).order_by(TraceEventRow.sequence)).scalars().all()
                trace_data = {"trace_id": trace.trace_id, "name": trace.name, "status": trace.status, "started_at": trace.started_at.isoformat(), "ended_at": trace.ended_at.isoformat() if trace.ended_at else None, "duration_ms": trace.duration_ms, "metadata": trace.metadata_json, "spans": [{"span_id": s.span_id, "name": s.name, "status": s.status, "started_at": s.started_at.isoformat(), "ended_at": s.ended_at.isoformat() if s.ended_at else None, "duration_ms": s.duration_ms, "metadata": s.metadata_json} for s in spans], "events": [{"event_id": e.event_id, "name": e.name, "timestamp": e.timestamp.isoformat(), "metadata": e.metadata_json} for e in events]}
            metrics = (row.metadata_json or {}).get("result", {})
            items.append({"run_id": row.run_id, "trace_id": row.trace_id, "status": row.status, "provider": row.provider or "unknown", "model": row.actual_model or row.requested_model or "unknown", "error": row.error, "latency_ms": trace.duration_ms if trace else None, "prompt_tokens": metrics.get("prompt_tokens"), "completion_tokens": metrics.get("completion_tokens"), "trace": trace_data})
        return items
