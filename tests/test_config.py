from app.core.config import Settings, settings


def test_default_model():
    assert settings.default_model == "qwen3:4b"


def test_default_provider():
    assert settings.default_provider == "ollama"


def test_groq_defaults_are_configured_without_a_key():
    configured = Settings(groq_api_key=None)

    assert configured.groq_api_key is None
    assert configured.groq_base_url == "https://api.groq.com/openai/v1"


def test_global_settings_have_safe_defaults():
    configured = Settings(groq_api_key=None)

    assert configured.ollama_host == "http://localhost:11434"
    assert configured.openrouter_base_url == "https://openrouter.ai/api/v1"
    assert configured.openrouter_requests_per_minute == 20
    assert configured.openrouter_requests_per_day == 50
    assert configured.run_log_path == "data/runs/runs.jsonl"
