from fastapi import APIRouter, HTTPException, Request

from app.api.schemas.models import ModelListResponse, ModelResponse

router = APIRouter(prefix="/api/v1/models", tags=["models"])


def _model_response(spec) -> ModelResponse:
    return ModelResponse(
        provider=spec.provider,
        model=spec.model,
        display_name=spec.display_name,
        enabled=spec.enabled,
        execution=spec.execution,
        credential_required=spec.credential_required,
        free_eligibility=spec.free_eligibility,
        eligibility_verified=spec.eligibility_verified,
        capabilities=sorted(spec.capabilities),
        metadata=spec.metadata,
    )


@router.get("", response_model=ModelListResponse)
def list_models(request: Request, provider: str | None = None):
    specs = request.app.state.container.catalog.list(provider=provider)
    return ModelListResponse(
        items=[_model_response(spec) for spec in specs],
        total=len(specs),
    )


@router.get("/{provider}/{model_id:path}", response_model=ModelResponse)
def get_model(request: Request, provider: str, model_id: str):
    try:
        spec = request.app.state.container.catalog.get(provider, model_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return _model_response(spec)
