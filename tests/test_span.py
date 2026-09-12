from app.core.span import Span


def test_span_starts_running():
    span = Span(
        name="model_generation"
    )

    assert span.span_id
    assert span.name == "model_generation"
    assert span.status == "running"
    assert span.ended_at is None


def test_span_finishes():
    span = Span(
        name="model_generation"
    )

    span.finish()

    assert span.status == "success"
    assert span.ended_at is not None
    assert span.duration_ms is not None
    assert span.duration_ms >= 0


def test_span_can_fail():
    span = Span(
        name="model_generation"
    )

    span.finish(
        status="error"
    )

    assert span.status == "error"


def test_span_serializes():
    span = Span(
        name="model_generation",
        metadata={
            "model": "qwen3:4b",
        },
    )

    span.finish()

    data = span.to_dict()

    assert data["span_id"] == span.span_id
    assert data["name"] == "model_generation"
    assert data["status"] == "success"
    assert data["metadata"]["model"] == "qwen3:4b"
    assert data["duration_ms"] >= 0