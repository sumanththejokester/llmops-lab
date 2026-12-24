from app.agent import (
    AgentConfig,
    CalculatorTool,
    ToolRegistry,
)
from app.agent.factory import build_agent_runtime


def test_agent_package_exports():
    config = AgentConfig()
    tool = CalculatorTool()
    registry = ToolRegistry()

    registry.register(tool)

    assert config.max_steps == 10
    assert registry.get("calculator") is tool


def test_calculator_can_be_used_through_registry():
    registry = ToolRegistry()
    registry.register(CalculatorTool())

    tool = registry.get("calculator")

    assert tool({"expression": "10 * 5 + 2"}) == 52


class _Gateway:
    pass


def test_python_tool_requires_explicit_trusted_local_opt_in():
    runtime = build_agent_runtime(_Gateway())
    assert "python" not in runtime.executor.tool_registry.list()

    trusted_runtime = build_agent_runtime(_Gateway(), enable_python=True)
    assert "python" in trusted_runtime.executor.tool_registry.list()
