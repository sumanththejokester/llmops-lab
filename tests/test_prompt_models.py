import pytest

from app.rag.prompting.models import PromptConfig, PromptResult


def test_default_prompt_config():
    config = PromptConfig()

    assert config.system_instruction
    assert config.include_sources is True


def test_custom_prompt_config():
    config = PromptConfig(
        system_instruction="Answer only from context.",
        include_sources=False,
    )

    assert config.system_instruction == "Answer only from context."
    assert config.include_sources is False


def test_empty_system_instruction():
    with pytest.raises(ValueError):
        PromptConfig(system_instruction="   ")


def test_prompt_result():
    result = PromptResult(
        system_prompt="System",
        user_prompt="User",
        full_prompt="System\nUser",
    )

    assert result.system_prompt == "System"
    assert result.user_prompt == "User"
    assert result.full_prompt == "System\nUser"


def test_prompt_result_character_count():
    result = PromptResult(
        system_prompt="System",
        user_prompt="User",
        full_prompt="System\nUser",
    )

    assert result.total_characters == len("System\nUser")