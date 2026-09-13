import pytest

from app.agent.base_tool import BaseTool


class EchoTool(BaseTool):
    name = "echo"
    description = "Returns the supplied value."

    def run(self, arguments):
        return arguments["value"]


def test_tool_has_name_and_description():
    tool = EchoTool()

    assert tool.name == "echo"
    assert tool.description == "Returns the supplied value."


def test_tool_runs():
    tool = EchoTool()

    result = tool.run({"value": "hello"})

    assert result == "hello"


def test_tool_callable():
    tool = EchoTool()

    result = tool({"value": "hello"})

    assert result == "hello"


def test_tool_validates_arguments():
    tool = EchoTool()

    with pytest.raises(TypeError, match="dictionary"):
        tool("hello")


def test_base_tool_is_abstract():
    with pytest.raises(TypeError):
        BaseTool()