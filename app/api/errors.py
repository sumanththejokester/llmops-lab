from dataclasses import dataclass
from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.models.errors import (
    AuthenticationError,
    AuthorizationError,
    InvalidProviderResponseError,
    ProviderConfigurationError,
    ProviderError,
    ProviderNetworkError,
    ProviderTimeoutError,
    RateLimitError,
    UnsupportedModelError,
    UnsupportedParameterError,
    classify_failure,
)


@dataclass
class ApiError(Exception):
    status_code: int
    code: str
    message: str
    details: Any = None


def _payload(request: Request, code: str, message: str, details=None) -> dict:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details,
            "request_id": getattr(request.state, "request_id", None),
        }
    }


async def api_error_handler(request: Request, exc: ApiError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=_payload(request, exc.code, exc.message, exc.details),
    )


async def validation_error_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content=_payload(
            request,
            "validation_error",
            "Request validation failed.",
            exc.errors(),
        ),
    )


async def http_error_handler(
    request: Request,
    exc: StarletteHTTPException,
) -> JSONResponse:
    detail = exc.detail
    message = detail if isinstance(detail, str) else "HTTP request failed."
    return JSONResponse(
        status_code=exc.status_code,
        content=_payload(request, "http_error", message),
        headers=exc.headers,
    )


def provider_error_status(exc: ProviderError) -> tuple[int, str]:
    if isinstance(exc, AuthenticationError):
        return 401, "provider_authentication_failed"
    if isinstance(exc, RateLimitError):
        return 429, "provider_rate_limited"
    if isinstance(exc, ProviderTimeoutError):
        return 504, "provider_timeout"
    if isinstance(exc, ProviderNetworkError):
        return 502, "provider_unavailable"
    if isinstance(
        exc,
        (
            ProviderConfigurationError,
            UnsupportedModelError,
            UnsupportedParameterError,
        ),
    ):
        return 400, "provider_configuration_error"
    if isinstance(exc, InvalidProviderResponseError):
        return 502, "invalid_provider_response"
    return 502, "provider_error"


async def provider_error_handler(
    request: Request,
    exc: ProviderError,
) -> JSONResponse:
    status, code = provider_error_status(exc)
    classification, retryable = classify_failure(exc)
    return JSONResponse(
        status_code=status,
        content=_payload(request, code, str(exc), {"classification": classification, "retryable": retryable}),
    )


async def unexpected_error_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content=_payload(
            request,
            "internal_error",
            "The request could not be completed.",
        ),
    )
