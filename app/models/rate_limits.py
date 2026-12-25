from app.core.config import settings
from app.core.rate_limiter import RateLimiter
from app.core.coordination import BackendRateLimiter, CoordinationBackend


_shared_limiters: dict[tuple[str, int, float], RateLimiter] = {}


def _shared(provider: str, max_requests: int, window_seconds: float) -> RateLimiter:
    key = (provider, max_requests, window_seconds)
    limiter = _shared_limiters.get(key)
    if limiter is None:
        limiter = RateLimiter(max_requests=max_requests, window_seconds=window_seconds)
        _shared_limiters[key] = limiter
    return limiter


def build_rate_limiters(backend: CoordinationBackend | None = None) -> dict[str, list[RateLimiter]]:
    """Build provider-specific rate limiters from application settings."""
    if backend is not None:
        return {
            "openrouter": [
                BackendRateLimiter(backend, "openrouter:minute", settings.openrouter_requests_per_minute, 60),
                BackendRateLimiter(backend, "openrouter:day", settings.openrouter_requests_per_day, 24 * 60 * 60),
            ],
        }
    return {
        "openrouter": [
            _shared("openrouter", settings.openrouter_requests_per_minute, 60),
            _shared("openrouter", settings.openrouter_requests_per_day, 24 * 60 * 60),
        ],
    }
