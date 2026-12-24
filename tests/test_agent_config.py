import pytest

from app.agent.config import AgentConfig


def test_agent_config_defaults():
    config = AgentConfig()

    assert config.max_steps == 10
    assert config.max_tool_calls == 10
    assert config.timeout_seconds == 120.0
    assert config.tools_enabled is True
    assert config.max_tool_output_chars == 10_000
    assert config.tool_timeout_seconds == 30.0


def test_agent_config_custom_values():
    config = AgentConfig(
        max_steps=5,
        max_tool_calls=3,
        timeout_seconds=30.0,
        tools_enabled=False,
        max_tool_output_chars=5000,
        tool_timeout_seconds=2.0,
    )

    assert config.max_steps == 5
    assert config.max_tool_calls == 3
    assert config.timeout_seconds == 30.0
    assert config.tools_enabled is False
    assert config.max_tool_output_chars == 5000
    assert config.tool_timeout_seconds == 2.0


def test_max_steps_must_be_positive():
    with pytest.raises(
        ValueError,
        match="max_steps",
    ):
        AgentConfig(max_steps=0)


def test_max_tool_calls_must_be_positive():
    with pytest.raises(
        ValueError,
        match="max_tool_calls",
    ):
        AgentConfig(max_tool_calls=0)


def test_timeout_must_be_positive():
    with pytest.raises(
        ValueError,
        match="timeout_seconds",
    ):
        AgentConfig(timeout_seconds=0)


def test_max_tool_output_must_be_positive():
    with pytest.raises(
        ValueError,
        match="max_tool_output_chars",
    ):
        AgentConfig(max_tool_output_chars=0)


def test_tool_timeout_must_be_positive():
    with pytest.raises(ValueError, match="tool_timeout_seconds"):
        AgentConfig(tool_timeout_seconds=0)


def test_config_is_immutable():
    config = AgentConfig()

    with pytest.raises(AttributeError):
        config.max_steps = 20
