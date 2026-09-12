from app.core.trace import Trace


def test_trace_starts_running():
    trace = Trace()

    assert trace.trace_id
    assert trace.status == "running"
    assert trace.ended_at is None


def test_trace_finishes():
    trace = Trace()

    trace.finish()

    assert trace.status == "success"
    assert trace.ended_at is not None
    assert trace.duration_ms is not None
    assert trace.duration_ms >= 0


def test_trace_can_fail():
    trace = Trace()

    trace.finish(status="error")

    assert trace.status == "error"


def test_trace_can_create_span():
    trace = Trace()

    span = trace.start_span(
        name="model_generation",
        metadata={
            "model": "qwen3:4b",
        },
    )

    assert span.name == "model_generation"
    assert span in trace.spans
    assert span.metadata["model"] == "qwen3:4b"


def test_trace_serializes_spans():
    trace = Trace()

    span = trace.start_span(
        name="model_generation"
    )

    span.finish()

    trace.finish()

    data = trace.to_dict()

    assert data["trace_id"] == trace.trace_id
    assert data["status"] == "success"
    assert len(data["spans"]) == 1
    assert data["spans"][0]["span_id"] == span.span_id
    assert data["spans"][0]["name"] == "model_generation"
    
def test_trace_can_add_event():
    trace = Trace()

    event = trace.add_event(
        name="model.request",
        metadata={
            "model": "qwen3:4b",
        },
    )

    assert event.name == "model.request"
    assert event in trace.events
    assert event.metadata["model"] == "qwen3:4b"


def test_trace_serializes_events():
    trace = Trace()

    event = trace.add_event(
        name="model.response",
        metadata={
            "completion_tokens": 100,
        },
    )

    trace.finish()

    data = trace.to_dict()

    assert len(data["events"]) == 1
    assert data["events"][0]["event_id"] == event.event_id
    assert data["events"][0]["name"] == "model.response"
    assert (
        data["events"][0]["metadata"]["completion_tokens"]
        == 100
    )