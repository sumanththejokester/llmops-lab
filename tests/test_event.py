from app.core.event import Event


def test_event_has_identity():
    event = Event(
        name="model.request"
    )

    assert event.event_id
    assert event.name == "model.request"
    assert event.timestamp is not None


def test_event_stores_metadata():
    event = Event(
        name="model.request",
        metadata={
            "model": "qwen3:4b",
            "provider": "ollama",
        },
    )

    assert event.metadata["model"] == "qwen3:4b"
    assert event.metadata["provider"] == "ollama"


def test_event_serializes():
    event = Event(
        name="model.response",
        metadata={
            "completion_tokens": 100,
        },
    )

    data = event.to_dict()

    assert data["event_id"] == event.event_id
    assert data["name"] == "model.response"
    assert data["metadata"]["completion_tokens"] == 100
    assert data["timestamp"]