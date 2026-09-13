from app.agent import (
    AgentConfig,
    CalculatorTool,
    ToolRegistry,
)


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