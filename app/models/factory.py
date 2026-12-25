from app.core.rate_limiter import RateLimiter
from app.core.config import settings
from app.core.coordination import CoordinationBackend, build_coordination_backend
from app.models.gateway import ModelGateway
from app.models.rate_limits import build_rate_limiters
from app.models.router_service import ModelRouter


def build_model_gateway(
    *,
    router: ModelRouter | None = None,
    rate_limiters: dict[str, list[RateLimiter]] | None = None,
    run_logger=None,
    coordination: CoordinationBackend | None = None,
) -> ModelGateway:
    """Build the application-wide model gateway."""
    coordination = coordination or build_coordination_backend(settings)
    return ModelGateway(
        router=router,
        rate_limiters=(
            rate_limiters
            if rate_limiters is not None
            else build_rate_limiters(coordination)
        ),
        run_logger=run_logger,
        coordination=coordination,
    )
