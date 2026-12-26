import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException, Request
from app.security.auth import Principal, current_principal
from fastapi.responses import StreamingResponse

router = APIRouter(prefix="/api/v1/jobs", tags=["jobs"])


@router.get("")
def list_jobs(request: Request, principal: Principal = Depends(current_principal)):
    manager = request.app.state.jobs
    items = [job.to_dict() for job in manager.list() if job.tenant_id == principal.tenant_id or job.tenant_id is None and principal.auth_type == "development"]
    return {"items": items}


@router.get("/{job_id}")
def get_job(job_id: str, request: Request, principal: Principal = Depends(current_principal)):
    try:
        job = request.app.state.jobs.get(job_id)
        if job.tenant_id != principal.tenant_id and not (job.tenant_id is None and principal.auth_type == "development"):
            raise KeyError(job_id)
        return job.to_dict()
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{job_id}/cancel")
def cancel_job(job_id: str, request: Request, principal: Principal = Depends(current_principal)):
    try:
        job = request.app.state.jobs.get(job_id)
        if job.tenant_id != principal.tenant_id and not (job.tenant_id is None and principal.auth_type == "development"):
            raise KeyError(job_id)
        return request.app.state.jobs.cancel(job_id).to_dict()
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/{job_id}/events")
async def job_events(job_id: str, request: Request, principal: Principal = Depends(current_principal)):
    manager = request.app.state.jobs
    try:
        job = manager.get(job_id)
        if job.tenant_id != principal.tenant_id and not (job.tenant_id is None and principal.auth_type == "development"):
            raise KeyError(job_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    async def stream():
        index = 0
        while True:
            events, terminal = manager.events_since(job_id, index)
            for event in events:
                index = event.get("event_id", index + 1)
                yield f"id: {index}\nevent: {event['event']}\ndata: {json.dumps(event)}\n\n"
            if terminal:
                break
            if await request.is_disconnected():
                break
            await asyncio.sleep(0.05)

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
