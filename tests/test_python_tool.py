import pytest

from app.agent.python_tool import PythonTool


def test_python_tool_prints_output():
    tool = PythonTool()

    result = tool({"code": "print(2 + 3)"})

    assert result["success"] is True
    assert result["stdout"] == "5\n"
    assert result["error"] is None


def test_python_tool_executes_multiple_statements():
    tool = PythonTool()

    result = tool({
        "code": """
x = 10
y = 20
print(x + y)
"""
    })

    assert result["success"] is True
    assert result["stdout"] == "30\n"


def test_python_tool_supports_common_builtins():
    tool = PythonTool()

    result = tool({
        "code": "print(sum([1, 2, 3]))"
    })

    assert result["success"] is True
    assert result["stdout"] == "6\n"


def test_python_tool_returns_errors():
    tool = PythonTool()

    result = tool({
        "code": "print(unknown_variable)"
    })

    assert result["success"] is False
    assert "NameError" in result["error"]


def test_python_tool_requires_code():
    tool = PythonTool()

    with pytest.raises(ValueError, match="code"):
        tool({"code": ""})


def test_python_tool_requires_string():
    tool = PythonTool()

    with pytest.raises(TypeError, match="string"):
        tool({"code": 123})


def test_python_tool_restricts_builtins():
    tool = PythonTool()

    result = tool({
        "code": "open('test.txt', 'w')"
    })

    assert result["success"] is False
    assert "NameError" in result["error"]


def test_python_tool_has_expected_metadata():
    tool = PythonTool()

    assert tool.name == "python"
    assert "Python" in tool.description