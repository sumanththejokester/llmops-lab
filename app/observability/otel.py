from __future__ import annotations

from contextlib import contextmanager
import os

try:
    from opentelemetry import trace
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor
except ImportError:
    trace = None


def configure() -> None:
    if trace is None or os.getenv("LLMOPS_OTEL_ENABLED", "false").lower() not in {"1", "true", "yes"}:
        return
    provider = TracerProvider()
    if os.getenv("LLMOPS_OTEL_CONSOLE_EXPORT", "false").lower() in {"1", "true", "yes"}:
        provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
    trace.set_tracer_provider(provider)


@contextmanager
def span(name: str, attributes: dict[str, str] | None = None):
    if trace is None:
        yield None
        return
    with trace.get_tracer("llmops-lab").start_as_current_span(name, attributes=attributes or {}) as current:
        yield current
