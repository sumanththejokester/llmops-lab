from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from app.core.config import settings
from app.core.ids import generate_run_id
from app.core.run import RunRecord
from app.core.run_logger import RunLogger, SqlRunLogger
from app.core.trace import Trace
from app.models.ollama_provider import OllamaProvider
from app.models.registry import ModelRegistry
from app.models.result import GenerationResult
from app.models.router import (
    RoutingDecision,
    RoutingRequest,
)
from app.models.router_service import ModelRouter
from app.models.openrouter_provider import OpenRouterProvider
from app.models.groq_provider import GroqProvider
from app.core.rate_limiter import RateLimiter
from app.core.coordination import CoordinationBackend, CoordinationUnavailable, LocalCoordinationBackend
from app.models.errors import RateLimitError, ProviderNetworkError, ProviderTimeoutError
from app.models.streaming import GenerationStreamEvent
import random
import time
from threading import BoundedSemaphore

@dataclass
class GatewayResult:
    generation: GenerationResult
    run_id: str
    trace_id: str


@dataclass
class RoutedGatewayResult:
    generation: GenerationResult
    run_id: str
    trace_id: str
    routing_decision: RoutingDecision


class ModelGateway:
    def __init__(
        self,
        run_logger: RunLogger | None = None,
        router: ModelRouter | None = None,
        rate_limiters: dict[str, list[RateLimiter]] | None = None,
        coordination: CoordinationBackend | None = None,
    ):
        self.providers = {
            "ollama": OllamaProvider(),
            "openrouter": OpenRouterProvider(),
            "groq": GroqProvider(),
        }
        
        self.rate_limiters = rate_limiters or {}
        self.coordination = coordination or LocalCoordinationBackend()

        self.run_logger = (
            run_logger
            if run_logger is not None
            else (
                RunLogger(settings.run_log_path)
            )
        )

        self.router = router
        self._inference_slots = BoundedSemaphore(max(1, settings.inference_max_concurrency))

    def _generate_provider(self, provider, prompt, model, **kwargs):
        permit = self.coordination.acquire_permit(
            "inference",
            settings.inference_max_concurrency,
            settings.inference_lease_seconds,
            settings.rate_limit_max_wait_seconds,
        )
        with permit:
            return self.providers[provider].generate(prompt=prompt, model=model, **kwargs)

    def _stream_provider(self, provider, prompt, model, **kwargs):
        permit = self.coordination.acquire_permit(
            "inference",
            settings.inference_max_concurrency,
            settings.inference_lease_seconds,
            settings.rate_limit_max_wait_seconds,
        )
        try:
            yield from self.providers[provider].stream(prompt=prompt, model=model, **kwargs)
        finally:
            permit.release()

    def generate(
        self,
        prompt: str,
        model: str | None = None,
        provider: str | None = None,
        **kwargs: Any,
    ) -> GenerationResult:
        result = self.generate_with_context(
            prompt=prompt,
            model=model,
            provider=provider,
            **kwargs,
        )

        return result.generation

    def generate_with_context(
        self,
        prompt: str,
        model: str | None = None,
        provider: str | None = None,
        **kwargs: Any,
    ) -> GatewayResult:
        provider = provider or settings.default_provider
        model = model or settings.default_model

        return self._generate(
            prompt=prompt,
            model=model,
            provider=provider,
            **kwargs,
        )

    def stream(
        self,
        prompt: str,
        model: str | None = None,
        provider: str | None = None,
        **kwargs: Any,
    ):
        """Stream native provider events through the same gateway policy boundary."""
        provider = provider or settings.default_provider
        model = model or settings.default_model
        if provider not in self.providers:
            raise ValueError(f"Unsupported provider: {provider}")
        for limiter in self.rate_limiters.get(provider, []):
            limiter.acquire(settings.rate_limit_max_wait_seconds)
        yield from self._stream_provider(provider, prompt, model, **kwargs)

    def generate_routed(
        self,
        prompt: str,
        routing_request: RoutingRequest | None = None,
        **generation_kwargs: Any,
    ) -> RoutedGatewayResult:
        if self.router is None:
            raise ValueError(
                "generate_routed requires a configured ModelRouter."
            )

        request = (
            routing_request
            if routing_request is not None
            else RoutingRequest(prompt=prompt)
        )

        decision = self.router.route(request)

        gateway_result = self._generate(
            prompt=prompt,
            model=decision.model,
            provider=decision.provider,
            **generation_kwargs,
        )

        return RoutedGatewayResult(
            generation=gateway_result.generation,
            run_id=gateway_result.run_id,
            trace_id=gateway_result.trace_id,
            routing_decision=decision,
        )

    def _generate(
        self,
        prompt: str,
        model: str,
        provider: str,
        **kwargs: Any,
    ) -> GatewayResult:
        parent_run_id = kwargs.pop("_parent_run_id", None)
        parent_trace_id = kwargs.pop("_parent_trace_id", None)
        run_id = generate_run_id()
        started_at = datetime.now(timezone.utc)

        trace = Trace(
            name="llm_generation"
        )

        trace.add_event(
            name="model.request",
            metadata={
                "provider": provider,
                "model": model,
                "parent_run_id": parent_run_id,
                "parent_trace_id": parent_trace_id,
                "prompt_length": len(prompt),
            },
        )

        model_span = trace.start_span(
            name="model_generation",
            metadata={
                "provider": provider,
                "model": model,
                "parent_run_id": parent_run_id,
                "parent_trace_id": parent_trace_id,
            },
        )

        try:
            if provider not in self.providers:
                raise ValueError(
                    f"Unsupported provider: {provider}"
                )
                
            for limiter in self.rate_limiters.get(provider, []):
                try:
                    limiter.acquire(settings.rate_limit_max_wait_seconds)
                except TypeError:
                    # Preserve compatibility with injected test/custom limiters
                    # that implement the original zero-argument protocol.
                    limiter.acquire()

            attempt = 0
            while True:
                try:
                    cooldown = self.coordination.cooldown_remaining(provider) if attempt == 0 else 0.0
                    if cooldown > 0:
                        raise RateLimitError(
                            f"Provider {provider} is cooling down.",
                            retry_after_seconds=cooldown,
                        )
                    generation = self._generate_provider(provider, prompt, model, **kwargs)
                    break
                except (RateLimitError, ProviderNetworkError, ProviderTimeoutError) as exc:
                    if settings.provider_cooldown_seconds > 0:
                        self.coordination.set_cooldown(
                            provider,
                            max(settings.provider_cooldown_seconds, getattr(exc, "retry_after_seconds", 0) or 0),
                            type(exc).__name__,
                        )
                    if attempt >= settings.provider_max_retries:
                        raise
                    retry_after = getattr(exc, "retry_after_seconds", None)
                    delay = retry_after if retry_after is not None else min(2 ** attempt, 4) + random.random() * 0.25
                    delay = max(delay, settings.provider_cooldown_seconds)
                    trace.add_event(
                        name="model.retry",
                        metadata={
                            "provider": provider,
                            "model": model,
                            "attempt": attempt + 1,
                            "delay_seconds": delay,
                            "error_type": type(exc).__name__,
                        },
                    )
                    time.sleep(delay)
                    attempt += 1

            model_span.metadata.update(
                {
                    "latency_ms": generation.latency_ms,
                    "prompt_tokens": generation.prompt_tokens,
                    "completion_tokens": generation.completion_tokens,
                    "tokens_per_second": generation.tokens_per_second,
                    "retry_count": attempt,
                }
            )

            model_span.finish(
                status="success"
            )

            trace.add_event(
                name="model.response",
                metadata={
                    "provider": provider,
                    "model": model,
                    "prompt_tokens": generation.prompt_tokens,
                    "completion_tokens": generation.completion_tokens,
                    "latency_ms": generation.latency_ms,
                    "retry_count": attempt,
                },
            )

        except Exception as exc:
            model_span.metadata["error"] = str(exc)

            model_span.finish(
                status="error"
            )

            trace.add_event(
                name="model.error",
                metadata={
                    "provider": provider,
                    "model": model,
                    "retry_count": attempt if "attempt" in locals() else 0,
                    "error": str(exc),
                },
            )

            trace.finish(
                status="error"
            )

            failed_run = RunRecord(
                run_id=run_id,
                trace_id=trace.trace_id,
                started_at=started_at,
                prompt=prompt,
                status="error",
                error=str(exc),
                metadata={
                    "trace": trace.to_dict(),
                    "provider": provider,
                    "model": model,
                },
            )

            self.run_logger.log(
                failed_run
            )

            raise

        trace.finish(
            status="success"
        )

        run = RunRecord(
            run_id=run_id,
            trace_id=trace.trace_id,
            started_at=started_at,
            prompt=prompt,
            result=generation,
            status="success",
            metadata={
                "trace": trace.to_dict(),
                "provider": provider,
                "model": model,
                "parent_run_id": parent_run_id,
                "parent_trace_id": parent_trace_id,
                "retry_count": attempt,
            },
        )

        self.run_logger.log(
            run
        )

        return GatewayResult(
            generation=generation,
            run_id=run_id,
            trace_id=trace.trace_id,
        )
