from app.core.config import settings


def test_default_model():
    assert settings.default_model == "qwen3:4b"


def test_default_provider():
    assert settings.default_provider == "ollama"