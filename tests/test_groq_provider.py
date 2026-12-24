import pytest

from app.core.config import Settings
from app.models.groq_provider import GroqProvider


def test_groq_provider_requires_api_key(monkeypatch):
    monkeypatch.setattr(
        "app.models.groq_provider.settings",
        Settings(groq_api_key=None),
    )
    provider = GroqProvider(api_key=None)

    with pytest.raises(ValueError, match="GROQ_API_KEY"):
        provider.generate("Hello", "openai/gpt-oss-20b")


def test_groq_provider_rejects_non_free_model():
    provider = GroqProvider(api_key="test-key")

    with pytest.raises(ValueError, match="free allowlist"):
        provider.generate("Hello", "llama-3.3-70b-versatile")


def test_groq_provider_maps_common_parameters(monkeypatch):
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "choices": [{"message": {"content": "Hello from Groq"}}],
                "usage": {"prompt_tokens": 4, "completion_tokens": 3},
            }

    def fake_post(url, headers, json, timeout):
        captured.update(url=url, headers=headers, json=json, timeout=timeout)
        return FakeResponse()

    monkeypatch.setattr("app.models.groq_provider.httpx.post", fake_post)
    result = GroqProvider(api_key="test-key").generate(
        "Say hello",
        "openai/gpt-oss-20b",
        num_predict=64,
        think=False,
    )

    assert result.text == "Hello from Groq"
    assert result.model == "openai/gpt-oss-20b"
    assert result.provider == "groq"
    assert result.prompt_tokens == 4
    assert captured["url"] == "https://api.groq.com/openai/v1/chat/completions"
    assert captured["json"]["max_tokens"] == 64
    assert "num_predict" not in captured["json"]
    assert "think" not in captured["json"]


def test_groq_provider_rejects_unsupported_parameters():
    provider = GroqProvider(api_key="test-key")

    with pytest.raises(ValueError, match="Unsupported Groq"):
        provider.generate(
            "Hello",
            "openai/gpt-oss-20b",
            unknown_option=True,
        )
