from fastapi import APIRouter, HTTPException, Query

from app.dashboard.data import load_runs, normalize_run

router = APIRouter(prefix="/api/v1", tags=["observability"])


@router.get("/runs")
def list_runs(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    records = [normalize_run(run) for run in load_runs()]
    page = records[offset : offset + limit]
    return {
        "items": page,
        "total": len(records),
        "limit": limit,
        "offset": offset,
    }


@router.get("/runs/{run_id}")
def get_run(run_id: str):
    records = [normalize_run(run) for run in load_runs()]
    for record in records:
        if record["run_id"] == run_id:
            return record
    raise HTTPException(status_code=404, detail=f"Run not found: {run_id}")


@router.get("/traces/{trace_id}")
def get_trace(trace_id: str):
    records = [normalize_run(run) for run in load_runs()]
    for record in records:
        if record["trace_id"] == trace_id:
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
