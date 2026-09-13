from app.agent import (
    AgentConfig,
    AgentExecutor,
    AgentPlanner,
    AgentResponseParser,
    AgentRuntime,
    AgentSafety,
    CalculatorTool,
    PythonTool,
    ToolRegistry,
)
from app.models.gateway import ModelGateway


def main():
    gateway = ModelGateway()

    registry = ToolRegistry()

    registry.register(CalculatorTool())
    registry.register(PythonTool())

    safety = AgentSafety(
        allowed_tools={
            "calculator",
            "python",
        }
    )

    executor = AgentExecutor(
        tool_registry=registry,
        safety=safety,
    )

    planner = AgentPlanner(
        gateway=gateway,
        tool_registry=registry,
        model="qwen3:4b",
        provider="ollama",
    )

    parser = AgentResponseParser()

    runtime = AgentRuntime(
        planner=planner,
        parser=parser,
        executor=executor,
        config=AgentConfig(
            max_steps=4,
            max_tool_calls=2,
        ),
    )

    result = runtime.run(
        "Calculate 125 * 8 and tell me the result.",
        temperature=0.0,
        num_predict=256,
        think=False,
    )

    print("\n=== AGENT RESULT ===")
    print(f"Success: {result.success}")
    print(f"Output: {result.output}")
    print(f"Steps: {result.step_count}")
    print(f"Tool calls: {result.tool_call_count}")

    if result.error:
        print(f"Error: {result.error}")

    print("\n=== TRAJECTORY ===")

    for step in result.steps:
        print(f"\nStep {step.step_number}")

        if step.model_output:
            print(f"Model: {step.model_output}")

        if step.tool_call:
            print(f"Tool: {step.tool_call.tool_name}")
            print(f"Arguments: {step.tool_call.arguments}")

        if step.tool_output is not None:
            print(f"Tool output: {step.tool_output}")

        if step.error:
            print(f"Error: {step.error}")


if __name__ == "__main__":
    main()