from fastapi import APIRouter, Depends, Response

from app.observability.metrics import render
from app.security.auth import require_authenticated

router = APIRouter(prefix="/metrics", tags=["metrics"], dependencies=[Depends(require_authenticated)])


@router.get("", response_class=Response)
def metrics() -> Response:
    return Response(render(), media_type="text/plain; version=0.0.4")
