from dataclasses import dataclass

from app.evaluation.agent_trajectory import AgentTrajectory
from app.evaluation.expected_trajectory import ExpectedTrajectory


@dataclass(frozen=True)
class EvaluationResult:
    passed: bool
    output_match: bool | None
    tools_match: bool | None
    step_limit_passed: bool | None
    reasons: list[str]


class AgentEvaluator:
    def evaluate(
        self,
        trajectory: AgentTrajectory,
        expected: ExpectedTrajectory,
    ) -> EvaluationResult:

        reasons: list[str] = []

        # 1. Check final output
        output_match = None

        if expected.expected_output is not None:
            output_match = (
                trajectory.final_output
                == expected.expected_output
            )

            if output_match:
                reasons.append("Final output matches expected output.")
            else:
                reasons.append(
                    "Final output does not match expected output."
                )

        # 2. Check expected tools
        tools_match = None

        if expected.expected_tools:
            actual_tools = [
                step.tool_call
                for step in trajectory.steps
                if step.tool_call is not None
            ]

            expected_tool_names = [
                tool.tool_name
                for tool in expected.expected_tools
            ]

            actual_tool_names = [
                tool.tool_name
                for tool in actual_tools
            ]

            tools_match = (
                actual_tool_names
                == expected_tool_names
            )

            if tools_match:
                reasons.append(
                    "Tool sequence matches expected tools."
                )
            else:
                reasons.append(
                    "Tool sequence does not match expected tools."
                )

        # 3. Check step limit
        step_limit_passed = None

        if expected.max_steps is not None:
            step_limit_passed = (
                trajectory.step_count
                <= expected.max_steps
            )

            if step_limit_passed:
                reasons.append("Step count is within the expected limit.")
            else:
                reasons.append("Step count exceeded the expected limit.")

        # 4. Overall result
        checks = [
            output_match,
            tools_match,
            step_limit_passed,
        ]

        passed = all(
            check is not False
            for check in checks
        ) and trajectory.success

        if trajectory.success:
            reasons.append("Agent execution completed successfully.")
        else:
            reasons.append("Agent execution was unsuccessful.")

        return EvaluationResult(
            passed=passed,
            output_match=output_match,
            tools_match=tools_match,
            step_limit_passed=step_limit_passed,
            reasons=reasons,
        )