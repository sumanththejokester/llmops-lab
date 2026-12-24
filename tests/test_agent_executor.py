import pytest
import time

from app.agent.base_tool import BaseTool
from app.agent.executor import AgentExecutor
from app.agent.models import ToolCall
from app.agent.registry import ToolRegistry
from app.agent.safety import AgentSafety


class EchoTool(BaseTool):
    name = "echo"
    description = "Echoes input."

    def run(self, arguments):
        return arguments["value"]


class FailingTool(BaseTool):
    name = "failing"
    description = "Always fails."

    def run(self, arguments):
        raise RuntimeError("something went wrong")


def test_executor_runs_tool():
    registry = ToolRegistry()
    registry.register(EchoTool())

    executor = AgentExecutor(registry)

    result = executor.execute(
        ToolCall(
            tool_name="echo",
            arguments={"value": "hello"},
        )
    )

    assert result.success is True
    assert result.tool_name == "echo"
    assert result.output == "hello"
    assert result.error is None


def test_executor_rejects_unknown_tool():
    executor = AgentExecutor(ToolRegistry())

    result = executor.execute(
        ToolCall(tool_name="missing")
    )

    assert result.success is False
    assert result.tool_name == "missing"
    assert "Unknown tool" in result.error


def test_executor_respects_safety():
    registry = ToolRegistry()
    registry.register(EchoTool())

    safety = AgentSafety(
        blocked_tools={"echo"}
    )

    executor = AgentExecutor(
        registry,
        safety=safety,
    )

    result = executor.execute(
        ToolCall(tool_name="echo")
    )

    assert result.success is False
    assert "blocked" in result.error.lower()


def test_executor_handles_tool_error():
    registry = ToolRegistry()
    registry.register(FailingTool())

    executor = AgentExecutor(registry)

    result = executor.execute(
        ToolCall(tool_name="failing")
    )

    assert result.success is False
    assert "RuntimeError" in result.error
    assert "something went wrong" in result.error


def test_executor_limits_string_output():
    registry = ToolRegistry()
    registry.register(EchoTool())

    executor = AgentExecutor(
        registry,
        max_output_chars=5,
    )

    result = executor.execute(
        ToolCall(
            tool_name="echo",
            arguments={"value": "123456789"},
        )
    )

    assert result.success is True
    assert result.output == "12345"


def test_executor_limits_dictionary_string_output():
    class DictTool(BaseTool):
        name = "dict_tool"
        description = "Returns a dictionary."

        def run(self, arguments):
            return {
                "short": "hello",
                "long": "123456789",
                "number": 42,
            }

    registry = ToolRegistry()
    registry.register(DictTool())

    executor = AgentExecutor(
        registry,
        max_output_chars=5,
    )

    result = executor.execute(
        ToolCall(tool_name="dict_tool")
    )

    assert result.output["short"] == "hello"
    assert result.output["long"] == "12345"
    assert result.output["number"] == 42


def test_executor_default_safety_allows_registered_tool():
    registry = ToolRegistry()
    registry.register(EchoTool())

    executor = AgentExecutor(registry)

    result = executor.execute(
        ToolCall(
            tool_name="echo",
            arguments={"value": "ok"},
        )
    )

    assert result.success is True


def test_executor_custom_output_limit_must_be_positive():
    with pytest.raises(ValueError, match="max_output_chars"):
        AgentExecutor(
            ToolRegistry(),
            max_output_chars=0,
        )


def test_executor_rejects_tools_when_disabled():
    registry = ToolRegistry()
    registry.register(EchoTool())
    executor = AgentExecutor(registry, tools_enabled=False)

    result = executor.execute(
        ToolCall(tool_name="echo", arguments={"value": "x"})
    )

    assert result.success is False
    assert "disabled" in result.error.lower()


def test_executor_returns_bounded_timeout():
    class SlowTool(BaseTool):
        name = "slow"
        description = "Sleeps."

        def run(self, arguments):
            time.sleep(0.2)
            return "done"

    registry = ToolRegistry()
    registry.register(SlowTool())
    executor = AgentExecutor(registry, timeout_seconds=0.01)

    result = executor.execute(ToolCall(tool_name="slow"))

    assert result.success is False
    assert "timed out" in result.error.lower()
    assert "may still be running" in result.error.lower()
