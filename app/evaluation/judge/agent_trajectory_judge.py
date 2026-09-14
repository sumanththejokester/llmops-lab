from app.evaluation.agent_trajectory import AgentTrajectory
from app.evaluation.expected_trajectory import ExpectedTrajectory
from app.evaluation.result import MetricResult
from app.models.gateway import ModelGateway


AGENT_JUDGE_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "task_success": {
            "type": "number",
            "minimum": 0,
            "maximum": 1,
        },
        "tool_use": {
            "type": "number",
            "minimum": 0,
            "maximum": 1,
        },
        "trajectory_quality": {
            "type": "number",
            "minimum": 0,
            "maximum": 1,
        },
        "final_answer_quality": {
            "type": "number",
            "minimum": 0,
            "maximum": 1,
        },
        "reason": {
            "type": "string",
        },
    },
    "required": [
        "task_success",
        "tool_use",
        "trajectory_quality",
        "final_answer_quality",
        "reason",
    ],
}


class AgentTrajectoryJudge:

    def __init__(
        self,
        gateway: ModelGateway,
        model: str | None = None,
        provider: str | None = None,
    ):
        self.gateway = gateway
        self.model = model
        self.provider = provider

    def evaluate(
        self,
        trajectory: AgentTrajectory,
        expected: ExpectedTrajectory | None = None,
    ) -> MetricResult:

        prompt = self._build_prompt(
            trajectory,
            expected,
        )

        result = self.gateway.generate(
            prompt=prompt,
            model=self.model,
            provider=self.provider,
            think=False,
            format=AGENT_JUDGE_RESPONSE_SCHEMA,
            options={
                "temperature": 0.0,
                "num_predict": 256,
            },
        )

        import json

        data = json.loads(result.text)

        dimensions = [
            data["task_success"],
            data["tool_use"],
            data["trajectory_quality"],
            data["final_answer_quality"],
        ]

        score = sum(dimensions) / len(dimensions)

        return MetricResult(
            name="agent_trajectory_judge",
            score=score,
            metadata={
                "task_success": data["task_success"],
                "tool_use": data["tool_use"],
                "trajectory_quality": data["trajectory_quality"],
                "final_answer_quality": data["final_answer_quality"],
                "reason": data["reason"],
                "judge_model": result.model,
                "judge_provider": result.provider,
                "judge_latency_ms": result.latency_ms,
                "judge_prompt_tokens": result.prompt_tokens,
                "judge_completion_tokens": result.completion_tokens,
                "judge_tokens_per_second": result.tokens_per_second,
            },
        )

    def _build_prompt(
        self,
        trajectory: AgentTrajectory,
        expected: ExpectedTrajectory | None,
    ) -> str:

        expected_output = (
            expected.expected_output
            if expected is not None
            else "(none)"
        )

        expected_tools = (
            [
                tool.tool_name
                for tool in expected.expected_tools
            ]
            if expected is not None
            else []
        )

        trajectory_text = []

        for step in trajectory.steps:
            trajectory_text.append(
                f"""
Step {step.step_number}:
Model output: {step.model_output}
Tool call: {step.tool_call}
Tool output: {step.tool_output}
Error: {step.error}
""".strip()
            )

        return f"""
You are an expert evaluator of AI agent executions.

Evaluate the complete agent trajectory.

USER INPUT:
{trajectory.input_text}

AGENT TRAJECTORY:
{"\n\n".join(trajectory_text)}

FINAL OUTPUT:
{trajectory.final_output}

EXPECTED OUTPUT:
{expected_output}

EXPECTED TOOLS:
{expected_tools}

Evaluate these dimensions:

1. task_success
   Did the agent actually accomplish the user's task?

2. tool_use
   Were the tools selected and used appropriately?

3. trajectory_quality
   Was the sequence of actions sensible, efficient, and free of unnecessary steps?

4. final_answer_quality
   Is the final answer correct, relevant, and appropriate?

Score every dimension from 0.0 to 1.0.

Return ONLY valid JSON with:
task_success
tool_use
trajectory_quality
final_answer_quality
reason

Do not include markdown.
Do not include reasoning outside the JSON.
""".strip()