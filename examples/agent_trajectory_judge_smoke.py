from app.agent.models import AgentStep, ToolCall
from app.evaluation.agent_trajectory import AgentTrajectory
from app.evaluation.expected_trajectory import (
    ExpectedToolCall,
    ExpectedTrajectory,
)
from app.evaluation.judge.agent_trajectory_judge import (
    AgentTrajectoryJudge,
)
from app.models.gateway import ModelGateway


def main():
    step1 = AgentStep(
        step_number=1,
        model_output=(
            'TOOL_CALL {"tool_name": "calculator", '
            '"arguments": {"expression": "125 * 8"}}'
        ),
        tool_call=ToolCall(
            tool_name="calculator",
            arguments={"expression": "125 * 8"},
        ),
        tool_output=1000,
    )

    step2 = AgentStep(
        step_number=2,
        model_output="FINAL 1000",
    )

    trajectory = AgentTrajectory(
        input_text="Calculate 125 * 8 and tell me the result.",
        steps=[step1, step2],
        final_output="1000",
        success=True,
    )

    expected = ExpectedTrajectory(
        expected_output="1000",
        expected_tools=[
            ExpectedToolCall(
                tool_name="calculator",
                arguments={"expression": "125 * 8"},
            )
        ],
        max_steps=3,
    )

    gateway = ModelGateway()

    judge = AgentTrajectoryJudge(
        gateway=gateway,
        model="qwen3:4b",
        provider="ollama",
    )

    result = judge.evaluate(
        trajectory=trajectory,
        expected=expected,
    )

    print("\n=== AGENT TRAJECTORY JUDGE ===")
    print(f"Score: {result.score:.3f}")

    print("\nDimensions:")
    print(f"Task success:       {result.metadata['task_success']}")
    print(f"Tool use:            {result.metadata['tool_use']}")
    print(
        f"Trajectory quality:  "
        f"{result.metadata['trajectory_quality']}"
    )
    print(
        f"Final answer quality: "
        f"{result.metadata['final_answer_quality']}"
    )

    print("\nReason:")
    print(result.metadata["reason"])

    print("\nJudge telemetry:")
    print(f"Model: {result.metadata['judge_model']}")
    print(f"Latency: {result.metadata['judge_latency_ms']:.2f} ms")
    print(f"Prompt tokens: {result.metadata['judge_prompt_tokens']}")
    print(
        f"Completion tokens: "
        f"{result.metadata['judge_completion_tokens']}"
    )
    print(
        f"Tokens/sec: "
        f"{result.metadata['judge_tokens_per_second']}"
    )


if __name__ == "__main__":
    main()