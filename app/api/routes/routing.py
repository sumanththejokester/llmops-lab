from fastapi import APIRouter, Request

from app.api.schemas.routing import (
    RoutingDecisionResponse,
    RoutingRequest,
)
from app.models.router import RoutingRequest as DomainRoutingRequest

router = APIRouter(prefix="/api/v1/routing", tags=["routing"])


@router.post("/decisions", response_model=RoutingDecisionResponse)
def routing_decision(payload: RoutingRequest, request: Request):
    container = request.app.state.container
    container.initialize()
    decision = container.router.route(
        DomainRoutingRequest(
            prompt=payload.prompt,
            task_type=payload.task_type,
            min_quality=payload.min_quality,
            max_latency_ms=payload.max_latency_ms,
            preferred_provider=payload.preferred_provider,
            preferred_model=payload.preferred_model,
            metadata=payload.metadata,
        )
    )
    return RoutingDecisionResponse(
        model=decision.model,
        provider=decision.provider,
        reason=decision.reason,
        metadata=decision.metadata,
    )
