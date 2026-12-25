import pytest

from app.core.config import Settings
from app.models.openrouter_provider import OpenRouterProvider


def test_openrouter_provider_raises_without_api_key(monkeypatch):
    monkeypatch.setattr(
        "app.models.openrouter_provider.settings",
        Settings(openrouter_api_key=None),
    )
    provider = OpenRouterProvider(api_key=None)

    with pytest.raises(ValueError, match="OPENROUTER_API_KEY"):
        provider.generate(
            prompt="Hello",
            model="test-model:free",
        )


def test_openrouter_provider_uses_configured_api_key():
    provider = OpenRouterProvider(api_key="test-key")

    assert provider.api_key == "test-key"
    assert provider.base_url == "https://openrouter.ai/api/v1"
    
def test_openrouter_provider_generates_from_http_response(monkeypatch):
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "choices": [
                    {
                        "message": {
                            "content": "Hello from OpenRouter"
                        }
                    }
                ],
                "usage": {
                    "prompt_tokens": 12,
                    "completion_tokens": 5,
                },
            }

    def fake_post(url, headers, json, timeout):
        captured["url"] = url
        captured["headers"] = headers
        captured["json"] = json
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr(
        "app.models.openrouter_provider.httpx.post",
        fake_post,
    )

    provider = OpenRouterProvider(
        api_key="test-key",
    )

    result = provider.generate(
        prompt="Say hello",
        model="test/free-model:free",
    )

    assert result.text == "Hello from OpenRouter"
    assert result.model == "test/free-model:free"
    assert result.provider == "openrouter"
    assert result.prompt_tokens == 12
    assert result.completion_tokens == 5

    assert captured["url"] == (
        "https://openrouter.ai/api/v1/chat/completions"
    )
    assert captured["headers"]["Authorization"] == "Bearer test-key"
    assert captured["json"]["model"] == "test/free-model:free"
    assert captured["json"]["messages"] == [
        {
            "role": "user",
            "content": "Say hello",
        }
    ]


def test_openrouter_provider_preserves_reasoning_only_completion(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "model": "resolved/free-model",
                "choices": [{
                    "message": {"content": None, "reasoning_content": "internal"},
                    "finish_reason": "length",
                }],
                "usage": {
                    "prompt_tokens": 3,
                    "completion_tokens": 4,
                    "total_tokens": 7,
                    "completion_tokens_details": {"reasoning_tokens": 4},
                },
            }

    monkeypatch.setattr("app.models.openrouter_provider.httpx.post", lambda *args, **kwargs: FakeResponse())
    result = OpenRouterProvider(api_key="test-key").generate("Answer", "openrouter/free")
    assert result.text == ""
    assert result.reasoning == "internal"
    assert result.reasoning_tokens == 4
    assert result.finish_reason == "length"
    assert result.actual_model == "resolved/free-model"


def test_openrouter_provider_maps_common_parameters(monkeypatch):
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "choices": [{"message": {"content": "Hello"}}],
                "usage": {},
            }

    def fake_post(url, headers, json, timeout):
        captured.update(url=url, headers=headers, json=json, timeout=timeout)
        return FakeResponse()

    monkeypatch.setattr("app.models.openrouter_provider.httpx.post", fake_post)

    OpenRouterProvider(api_key="test-key").generate(
        "Say hello",
        "openrouter/free",
        num_predict=32,
        think=False,
    )

    assert captured["json"]["max_tokens"] == 32
    assert "num_predict" not in captured["json"]
    assert "think" not in captured["json"]


def test_openrouter_provider_rejects_unsupported_parameters():
    provider = OpenRouterProvider(api_key="test-key")

    with pytest.raises(ValueError, match="Unsupported OpenRouter"):
        provider.generate(
            "Hello",
            "openrouter/free",
            unknown_option=True,
        )
