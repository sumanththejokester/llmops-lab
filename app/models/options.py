"""Provider-neutral generation option normalization.

Adapters remain responsible for translating the normalized options to their
wire format. This module only resolves aliases and validates common values.
"""

from typing import Any

from app.models.errors import UnsupportedParameterError


COMMON_OPTIONS = frozenset({
    "temperature",
    "max_tokens",
    "top_p",
    "stop",
    "seed",
    "think",
    "reasoning_effort",
    "timeout",
    "response_format",
    "tools",
    "tool_choice",
})


def normalize_generation_options(kwargs: dict[str, Any]) -> dict[str, Any]:
    """Return canonical common options while preserving provider extensions.

    ``num_predict`` is retained as a legacy alias for ``max_tokens``. The
    provider adapters decide whether each canonical option is supported.
    """
    normalized = dict(kwargs)
    if "num_predict" in normalized:
        if "max_tokens" in normalized:
            raise ValueError("Use either num_predict or max_tokens, not both.")
        normalized["max_tokens"] = normalized.pop("num_predict")

    if "temperature" in normalized and normalized["temperature"] is not None:
        if not isinstance(normalized["temperature"], (int, float)):
            raise ValueError("temperature must be numeric.")
        if normalized["temperature"] < 0:
            raise ValueError("temperature must be non-negative.")

    if "max_tokens" in normalized and normalized["max_tokens"] is not None:
        if not isinstance(normalized["max_tokens"], int) or normalized["max_tokens"] <= 0:
            raise ValueError("max_tokens must be a positive integer.")

    if "top_p" in normalized and normalized["top_p"] is not None:
        if not isinstance(normalized["top_p"], (int, float)) or not 0 < normalized["top_p"] <= 1:
            raise ValueError("top_p must be greater than 0 and at most 1.")

    if "think" in normalized and normalized["think"] is not None and not isinstance(normalized["think"], bool):
        raise ValueError("think must be a boolean.")

    return normalized


def reject_unsupported(options: dict[str, Any], supported: set[str], provider: str) -> None:
    unsupported = set(options) - supported
    if unsupported:
        raise UnsupportedParameterError(
            f"Unsupported {provider} generation parameters: "
            + ", ".join(sorted(unsupported))
        )
