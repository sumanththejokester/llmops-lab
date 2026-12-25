import json

from fastapi.testclient import TestClient

from app.api.dependencies import ApplicationContainer
from app.api.main import create_app
from app.models.result import GenerationResult
from app.models.streaming import GenerationStreamEvent
from app.models.streaming_http import iter_openai_sse


class EmptyReasoningGateway:
    def stream(self, prompt, model=None, provider=None, **kwargs):
        yield GenerationStreamEvent(
            type="started",
            metadata={"requested_model": model, "provider": provider},
        )
        yield GenerationStreamEvent(type="reasoning_delta", reasoning="internal")
        yield GenerationStreamEvent(
            type="usage",
            usage={"prompt_tokens": 3, "completion_tokens": 4, "total_tokens": 7, "reasoning_tokens": 4},
            metadata={"actual_model": "resolved/free-model"},
        )
        yield GenerationStreamEvent(
            type="completed",
            finish_reason="length",
            metadata={
                "actual_model": "resolved/free-model",
                "usage": {"prompt_tokens": 3, "completion_tokens": 4, "total_tokens": 7, "reasoning_tokens": 4},
            },
        )


def test_openai_sse_preserves_reasoning_usage_finish_and_actual_model():
    class Response:
        def iter_lines(self):
            return iter(
                [
                    'data: {"model":"resolved/free-model","choices":[{"delta":{"reasoning_content":"internal"},"finish_reason":null}]}',
                    'data: {"model":"resolved/free-model","choices":[],"usage":{"prompt_tokens":3,"completion_tokens":4,"total_tokens":7,"completion_tokens_details":{"reasoning_tokens":4}}}',
                    "data: [DONE]",
                ]
            )

    events = list(iter_openai_sse(Response()))
    usage = next(event for event in events if event.type == "usage")
    completed = next(event for event in events if event.type == "completed")
    assert usage.usage["reasoning_tokens"] == 4
    assert completed.finish_reason == "stop"
    assert completed.metadata["actual_model"] == "resolved/free-model"


def test_reasoning_only_budget_exhaustion_is_not_a_successful_chat_answer():
    container = ApplicationContainer(gateway=EmptyReasoningGateway())
    with TestClient(create_app(container)) as client:
        created = client.post(
            "/api/v1/chat/conversations",
            json={"provider": "openrouter", "model": "openrouter/free"},
        )
        conversation_id = created.json()["conversation_id"]
        with client.stream(
            "POST",
            f"/api/v1/chat/conversations/{conversation_id}/messages/stream",
            json={"content": "Answer briefly"},
        ) as response:
            body = "".join(response.iter_text())

        assert response.status_code == 200
        assert '"finish_reason": "length"' in body
        assert '"actual_model": "resolved/free-model"' in body
        assert '"error_classification": "empty_user_answer"' in body
        conversation = client.get(
            f"/api/v1/chat/conversations/{conversation_id}"
        ).json()
        assert conversation["message_count"] == 1


def test_generation_result_keeps_requested_and_actual_model_identities():
    result = GenerationResult(
        text="answer",
        model="router/alias",
        requested_model="router/alias",
        actual_model="provider/served-model",
        provider="openrouter",
        latency_ms=1,
        reasoning_tokens=2,
        finish_reason="stop",
    )
    assert result.requested_model == "router/alias"
    assert result.actual_model == "provider/served-model"
    assert result.reasoning_tokens == 2
