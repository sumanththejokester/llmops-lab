from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.core.config import settings
from app.persistence.operation_results import SqlOperationResultRepository
from app.security.auth import Principal, current_principal

router = APIRouter(prefix="/api/v1", tags=["results"])


def _repository(request: Request) -> SqlOperationResultRepository:
    if settings.persistence_backend != "postgresql":
        raise HTTPException(status_code=409, detail="Result APIs require PostgreSQL persistence mode.")
    database = getattr(getattr(request.app.state, "container", None), "database", None)
    if database is None:
        raise HTTPException(status_code=503, detail="PostgreSQL persistence is not configured.")
    return SqlOperationResultRepository(database)


@router.get("/results")
def list_results(
    request: Request,
    operation_type: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    principal: Principal = Depends(current_principal),
):
    result = _repository(request).list(operation_type=operation_type, limit=limit, offset=offset)
    if principal.auth_type == "development":
        return result
    result["items"] = [item for item in result["items"] if item.get("tenant_id") == principal.tenant_id]
    result["total"] = len(result["items"])
    return result


@router.get("/results/{result_id}")
def get_result(result_id: str, request: Request, principal: Principal = Depends(current_principal)):
    result = _repository(request).get(result_id)
    if result is None or (principal.auth_type != "development" and result.get("tenant_id") != principal.tenant_id):
        raise HTTPException(status_code=404, detail=f"Result not found: {result_id}")
    return result


@router.get("/jobs/{job_id}/results")
def get_job_results(job_id: str, request: Request, principal: Principal = Depends(current_principal)):
    items = _repository(request).get_by_job(job_id)
    if principal.auth_type != "development":
        items = [item for item in items if item.get("tenant_id") == principal.tenant_id]
    return {"items": items}
