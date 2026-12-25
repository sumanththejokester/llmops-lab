from time import perf_counter

import httpx

from app.core.config import settings
from app.models.provider import ModelProvider
from app.models.result import GenerationResult
from app.models.errors import (
    AuthenticationError,
    InvalidProviderResponseError,
    ProviderConfigurationError,
    ProviderNetworkError,
    ProviderTimeoutError,
    RateLimitError,
    UnsupportedModelError,
)
from app.models.options import normalize_generation_options, reject_unsupported
from app.models.streaming import GenerationStreamEvent
from app.models.streaming_http import iter_openai_sse


def _build_payload(prompt: str, model: str, kwargs: dict) -> dict:
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
    }

    normalized = normalize_generation_options(kwargs)
    normalized.pop("timeout", None)

    think = normalized.pop("think", False)
    if think:
        raise ProviderConfigurationError(
            "OpenRouter reasoning controls are not normalized yet; omit think."
        )

    supported = {
        "temperature",
        "max_tokens",
        "top_p",
        "stop",
        "seed",
        "response_format",
        "tools",
        "tool_choice",
    }
    reject_unsupported(normalized, supported, "OpenRouter")

    payload.update(normalized)
    return payload


class OpenRouterProvider(ModelProvider):
    """Model provider for OpenRouter's OpenAI-compatible chat API."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout: float = 120.0,
    ):
        self.api_key = api_key or settings.openrouter_api_key
        self.base_url = (
            base_url or settings.openrouter_base_url
        ).rstrip("/")
        self.timeout = timeout

    def generate(
        self,
        prompt: str,
        model: str,
        **kwargs,
    ) -> GenerationResult:
        if not self.api_key:
            raise ProviderConfigurationError(
                "OPENROUTER_API_KEY is not configured."
            )

        if model != "openrouter/free" and not model.endswith(":free"):
            raise UnsupportedModelError(
                "OpenRouter model must be openrouter/free or a :free variant."
            )

        started = perf_counter()

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            response = httpx.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=_build_payload(prompt, model, kwargs),
                timeout=kwargs.get("timeout", self.timeout),
            )
            response.raise_for_status()
        except httpx.TimeoutException as exc:
            raise ProviderTimeoutError("OpenRouter request timed out.") from exc
        except httpx.NetworkError as exc:
            raise ProviderNetworkError("OpenRouter request failed: network error.") from exc
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if status in (401, 403):
                raise AuthenticationError("OpenRouter authentication failed.") from exc
            if status == 429:
                retry_after = exc.response.headers.get("Retry-After")
                try:
                    retry_seconds = float(retry_after) if retry_after else None
                except ValueError:
                    retry_seconds = None
                raise RateLimitError("OpenRouter rate limit exceeded.", retry_seconds) from exc
            raise ProviderConfigurationError(
                f"OpenRouter request failed with HTTP {status}."
            ) from exc

        data = response.json()

        elapsed_ms = (perf_counter() - started) * 1000

        try:
            choice = data["choices"][0]
            message = choice["message"]
            text = message.get("content")
            reasoning = message.get("reasoning_content") or message.get("reasoning")
        except (KeyError, IndexError, TypeError) as exc:
            raise InvalidProviderResponseError(
                "OpenRouter response has an invalid chat shape."
            ) from exc

        if text is None:
            text = ""
        if not isinstance(text, str):
            raise InvalidProviderResponseError(
                "OpenRouter response content must be a string."
            )

        usage = data.get("usage") or {}
        details = usage.get("completion_tokens_details") or {}

        return GenerationResult(
            text=text,
            model=model,
            provider="openrouter",
            latency_ms=elapsed_ms,
            prompt_tokens=usage.get("prompt_tokens"),
            completion_tokens=usage.get("completion_tokens"),
            total_tokens=usage.get("total_tokens"),
            requested_model=model,
            actual_model=data.get("model"),
            finish_reason=choice.get("finish_reason"),
            reasoning=reasoning if isinstance(reasoning, str) else None,
            reasoning_tokens=details.get("reasoning_tokens"),
            provider_metadata={"id": data.get("id")} if data.get("id") else None,
        )

    def stream(self, prompt: str, model: str, **kwargs):
        if not self.api_key:
            raise ProviderConfigurationError("OPENROUTER_API_KEY is not configured.")
        if model != "openrouter/free" and not model.endswith(":free"):
            raise UnsupportedModelError("OpenRouter model must be openrouter/free or a :free variant.")
        payload = _build_payload(prompt, model, kwargs)
        payload["stream"] = True
        yield GenerationStreamEvent(type="started", metadata={"provider": "openrouter", "model": model})
        try:
            with httpx.stream(
                "POST", f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                json=payload, timeout=kwargs.get("timeout", self.timeout),
            ) as response:
                response.raise_for_status()
                yield from iter_openai_sse(response)
        except httpx.TimeoutException as exc:
            raise ProviderTimeoutError("OpenRouter streaming request timed out.") from exc
        except httpx.NetworkError as exc:
            raise ProviderNetworkError("OpenRouter streaming request failed: network error.") from exc
