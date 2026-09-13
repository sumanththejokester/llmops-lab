import pytest

from app.agent.base_tool import BaseTool
from app.agent.registry import ToolRegistry


class EchoTool(BaseTool):
    name = "echo"
    description = "Echoes a value."

    def run(self, arguments):
        return arguments["value"]


class CalculatorTool(BaseTool):
    name = "calculator"
    description = "Performs calculations."

    def run(self, arguments):
        return arguments["expression"]


def test_register_and_get_tool():
    registry = ToolRegistry()
    tool = EchoTool()

    registry.register(tool)

    assert registry.get("echo") is tool


def test_has_tool():
    registry = ToolRegistry()

    registry.register(EchoTool())

    assert registry.has("echo")
    assert not registry.has("calculator")


def test_list_tools():
    registry = ToolRegistry()

    registry.register(CalculatorTool())
    registry.register(EchoTool())

    assert registry.list() == ["calculator", "echo"]


def test_register_many():
    registry = ToolRegistry()

    registry.register_many([
        EchoTool(),
        CalculatorTool(),
    ])

    assert len(registry) == 2
    assert registry.list() == ["calculator", "echo"]


def test_duplicate_tool_rejected():
    registry = ToolRegistry()

    registry.register(EchoTool())

    with pytest.raises(ValueError, match="already registered"):
        registry.register(EchoTool())


def test_unknown_tool_rejected():
    registry = ToolRegistry()

    with pytest.raises(KeyError, match="Unknown tool"):
        registry.get("missing")


def test_remove_tool():
    registry = ToolRegistry()

    registry.register(EchoTool())
    registry.remove("echo")

    assert not registry.has("echo")
    assert len(registry) == 0


def test_remove_unknown_tool_rejected():
    registry = ToolRegistry()

    with pytest.raises(KeyError, match="Unknown tool"):
        registry.remove("missing")


def test_registry_length():
    registry = ToolRegistry()

    assert len(registry) == 0

    registry.register(EchoTool())
    assert len(registry) == 1