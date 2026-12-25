from app.core.rate_limiter import RateLimiter
from app.models.gateway import ModelGateway
from app.models.rate_limits import build_rate_limiters
from app.models.router_service import ModelRouter


def build_model_gateway(
    *,
    router: ModelRouter | None = None,
    rate_limiters: dict[str, list[RateLimiter]] | None = None,
    run_logger=None,
) -> ModelGateway:
    """Build the application-wide model gateway."""
    return ModelGateway(
        router=router,
        rate_limiters=(
            rate_limiters
            if rate_limiters is not None
            else build_rate_limiters()
        ),
        run_logger=run_logger,
    )
