from app.agent import (
    AgentConfig,
    AgentExecutor,
    AgentPlanner,
    AgentResponseParser,
    AgentRuntime,
    AgentSafety,
    CalculatorTool,
    ToolRegistry,
)
from app.evaluation.agent_evaluator import AgentEvaluator
from app.evaluation.agent_trajectory import AgentTrajectory
from app.evaluation.expected_trajectory import (
    ExpectedToolCall,
    ExpectedTrajectory,
)
from app.evaluation.failure_classifier import classify_failure
from app.evaluation.judge.agent_trajectory_judge import (
    AgentTrajectoryJudge,
)
from app.models.gateway import ModelGateway


def main():
    gateway = ModelGateway()

    registry = ToolRegistry()
    registry.register(CalculatorTool())

    safety = AgentSafety(
        allowed_tools={"calculator"},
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

    runtime = AgentRuntime(
        planner=planner,
        parser=AgentResponseParser(),
        executor=executor,
        config=AgentConfig(
            max_steps=4,
            max_tool_calls=2,
        ),
    )

    user_input = (
        "Calculate 125 * 8 and tell me the result."
    )

    agent_result = runtime.run(
        user_input,
        temperature=0.0,
        num_predict=256,
        think=False,
    )

    trajectory = AgentTrajectory.from_agent_result(
        agent_result
    )

    expected = ExpectedTrajectory(
        expected_output="1000",
        expected_tools=[
            ExpectedToolCall(
                tool_name="calculator",
                arguments={
                    "expression": "125 * 8"
                },
            )
        ],
        max_steps=4,
    )

    deterministic = AgentEvaluator().evaluate(
        trajectory,
        expected,
    )

    failure = classify_failure(
        trajectory,
        deterministic,
    )

    print("\n=== DETERMINISTIC EVALUATION ===")
    print(f"Passed: {deterministic.passed}")
    print(f"Output match: {deterministic.output_match}")
    print(f"Tools match: {deterministic.tools_match}")
    print(
        f"Step limit passed: "
        f"{deterministic.step_limit_passed}"
    )
    print(f"Failure type: {failure.value}")

    print("\nReasons:")
    for reason in deterministic.reasons:
        print(f"- {reason}")

    judge = AgentTrajectoryJudge(
        gateway=gateway,
        model="qwen3:4b",
        provider="ollama",
    )

    llm_result = judge.evaluate(
        trajectory=trajectory,
        expected=expected,
    )

    print("\n=== LLM TRAJECTORY JUDGE ===")
    print(f"Score: {llm_result.score:.3f}")
    print(
        f"Task success: "
        f"{llm_result.metadata['task_success']}"
    )
    print(
        f"Tool use: "
        f"{llm_result.metadata['tool_use']}"
    )
    print(
        f"Trajectory quality: "
        f"{llm_result.metadata['trajectory_quality']}"
    )
    print(
        f"Final answer quality: "
        f"{llm_result.metadata['final_answer_quality']}"
    )
    print(f"Reason: {llm_result.metadata['reason']}")


if __name__ == "__main__":
    main()