from enum import Enum

from app.evaluation.agent_evaluator import EvaluationResult
from app.evaluation.agent_trajectory import AgentTrajectory


class FailureType(str, Enum):
    NONE = "none"
    OUTPUT_FAILURE = "output_failure"
    TOOL_SELECTION_FAILURE = "tool_selection_failure"
    TOOL_EXECUTION_FAILURE = "tool_execution_failure"
    STEP_LIMIT_FAILURE = "step_limit_failure"
    EXECUTION_FAILURE = "execution_failure"


def classify_failure(
    trajectory: AgentTrajectory,
    evaluation: EvaluationResult,
) -> FailureType:

    if evaluation.passed:
        return FailureType.NONE

    if not trajectory.success:
        if trajectory.tool_failure_count > 0:
            return FailureType.TOOL_EXECUTION_FAILURE

        if (
            evaluation.step_limit_passed is False
            or trajectory.error == "Maximum agent steps reached."
        ):
            return FailureType.STEP_LIMIT_FAILURE

        return FailureType.EXECUTION_FAILURE

    if evaluation.tools_match is False:
        return FailureType.TOOL_SELECTION_FAILURE

    if evaluation.output_match is False:
        return FailureType.OUTPUT_FAILURE

    if evaluation.step_limit_passed is False:
        return FailureType.STEP_LIMIT_FAILURE

    return FailureType.EXECUTION_FAILURE