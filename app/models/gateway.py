from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from app.core.config import settings
from app.core.ids import generate_run_id
from app.core.run import RunRecord
from app.core.run_logger import RunLogger
from app.core.trace import Trace
from app.models.ollama_provider import OllamaProvider
from app.models.registry import ModelRegistry
from app.models.result import GenerationResult
from app.models.router import (
    RoutingDecision,
    RoutingRequest,
)
from app.models.router_service import ModelRouter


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
    ):
        self.providers = {
            "ollama": OllamaProvider()
        }

        self.run_logger = (
            run_logger
            if run_logger is not None
            else RunLogger(settings.run_log_path)
        )

        self.router = router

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
                "prompt_length": len(prompt),
            },
        )

        model_span = trace.start_span(
            name="model_generation",
            metadata={
                "provider": provider,
                "model": model,
            },
        )

        try:
            if provider not in self.providers:
                raise ValueError(
                    f"Unsupported provider: {provider}"
                )

            generation = self.providers[
                provider
            ].generate(
                prompt=prompt,
                model=model,
                **kwargs,
            )

            model_span.metadata.update(
                {
                    "latency_ms": generation.latency_ms,
                    "prompt_tokens": generation.prompt_tokens,
                    "completion_tokens": generation.completion_tokens,
                    "tokens_per_second": generation.tokens_per_second,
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