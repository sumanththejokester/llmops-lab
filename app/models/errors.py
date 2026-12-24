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
