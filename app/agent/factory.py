from app.agent import (
    AgentConfig,
    AgentExecutor,
    AgentPlanner,
    AgentResponseParser,
    AgentRuntime,
    AgentSafety,
    CalculatorTool,
    FilesystemTool,
    PythonTool,
    ToolRegistry,
)
from app.models.gateway import ModelGateway


def build_agent_runtime(
    gateway: ModelGateway,
    *,
    model: str | None = None,
    provider: str | None = None,
    enable_python: bool = False,
) -> AgentRuntime:
    """Build the application-level agent runtime."""

    registry = ToolRegistry()

    registry.register(CalculatorTool())
    if enable_python:
        registry.register(PythonTool())
    registry.register(FilesystemTool())

    safety = AgentSafety(
        allowed_tools={
            "calculator",
            "filesystem",
        }
    )
    if enable_python:
        safety.allowed_tools.add("python")

    executor = AgentExecutor(
        tool_registry=registry,
        safety=safety,
        timeout_seconds=AgentConfig().tool_timeout_seconds,
    )

    planner = AgentPlanner(
        gateway=gateway,
        tool_registry=registry,
        model=model,
        provider=provider,
    )

    return AgentRuntime(
        planner=planner,
        parser=AgentResponseParser(),
        executor=executor,
        config=AgentConfig(),
    )
