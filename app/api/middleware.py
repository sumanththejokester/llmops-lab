import time
from uuid import uuid4

from fastapi import Request
from app.observability.metrics import increment
from app.observability.otel import span


async def correlation_middleware(request: Request, call_next):
    try:
        content_length = int(request.headers.get("content-length", "0"))
    except ValueError:
        content_length = 0
    if content_length > 10 * 1024 * 1024:
        from fastapi import HTTPException
        raise HTTPException(status_code=413, detail="Request exceeds the configured size limit.")
    request_id = request.headers.get("X-Request-ID") or str(uuid4())
    request.state.request_id = request_id
    started = time.perf_counter()
    with span("http.request", {"http.method": request.method, "http.route": request.url.path}):
        response = await call_next(request)
    increment("llmops_api_requests_total", {"method": request.method, "route": request.url.path, "status": str(response.status_code)})
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time-Ms"] = str(
        round((time.perf_counter() - started) * 1000, 3)
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'"
    return response
