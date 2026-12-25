"""Typed errors shared by model providers and the gateway."""


class ProviderError(RuntimeError):
    """Base class for an operational provider failure."""


class ProviderConfigurationError(ValueError, ProviderError):
    """The provider cannot be called with the current configuration."""


class UnsupportedModelError(ProviderConfigurationError):
    """The requested model is not allowed or available."""


class UnsupportedParameterError(ProviderConfigurationError):
    """The provider does not support a requested generation option."""


class AuthenticationError(ProviderError):
    """The provider rejected credentials."""


class RateLimitError(ProviderError):
    """The provider rejected a request because of quota/rate limits."""

    def __init__(self, message: str, retry_after_seconds: float | None = None):
        super().__init__(message)
        self.retry_after_seconds = retry_after_seconds


class ProviderTimeoutError(ProviderError):
    """The provider request timed out."""


class ProviderNetworkError(ProviderError):
    """The provider could not be reached."""


class InvalidProviderResponseError(ProviderError):
    """The provider returned an invalid or empty generation response."""


class AuthorizationError(ProviderError):
    """Credentials exist but are not authorized for the requested operation."""


class InvalidProviderRequestError(ProviderConfigurationError):
    """The provider rejected a syntactically valid but semantically invalid request."""


class ModelUnavailableError(ProviderError):
    """A known model is temporarily unavailable at the provider."""


class QuotaExhaustedError(RateLimitError):
    """The provider account quota is exhausted rather than merely burst limited."""


class ProviderCooldownError(RateLimitError):
    """A local/shared cooldown intentionally prevented a provider call."""


class RuntimeProviderError(ProviderError):
    """Provider runtime failed after accepting the request."""


class ToolValidationError(ValueError):
    """A proposed tool action failed schema or policy validation."""


class ToolExecutionError(RuntimeError):
    """An authorized tool could not execute successfully."""


class ToolPermissionDenied(PermissionError):
    """A tool call was rejected by the runtime policy."""


class AmbiguousExternalExecution(ProviderError):
    """The client cannot determine whether an external side effect completed."""


class CancellationError(ProviderError):
    """Execution was cooperatively cancelled; external interruption is not implied."""


def classify_failure(exc: BaseException) -> tuple[str, bool]:
    """Return a stable safe classification and whether retry is appropriate."""
    mapping = {
        AuthenticationError: ("authentication", False),
        AuthorizationError: ("authorization", False),
        InvalidProviderRequestError: ("invalid_request", False),
        UnsupportedModelError: ("unsupported_model", False),
        ModelUnavailableError: ("model_unavailable", True),
        QuotaExhaustedError: ("quota_exhausted", False),
        ProviderCooldownError: ("provider_cooldown", True),
        RateLimitError: ("rate_limit", True),
        ProviderTimeoutError: ("read_timeout", True),
        ProviderNetworkError: ("network_failure", True),
        InvalidProviderResponseError: ("malformed_response", True),
        RuntimeProviderError: ("runtime_failure", False),
        ToolValidationError: ("tool_validation", False),
        ToolPermissionDenied: ("tool_permission_denied", False),
        ToolExecutionError: ("tool_execution", False),
        CancellationError: ("cancelled", False),
        AmbiguousExternalExecution: ("ambiguous_external_execution", False),
    }
    for error_type, result in mapping.items():
        if isinstance(exc, error_type):
            return result
    return "application_failure", False
