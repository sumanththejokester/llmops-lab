from typing import Any

from app.agent.config import AgentConfig
from app.agent.executor import AgentExecutor
from app.agent.models import AgentResult, AgentState, AgentStep
from app.agent.parser import AgentResponseParser
from app.agent.planner import AgentPlanner


class AgentRuntime:
    def __init__(
        self,
        planner: AgentPlanner,
        parser: AgentResponseParser,
        executor: AgentExecutor,
        config: AgentConfig | None = None,
    ):
        self.planner = planner
        self.parser = parser
        self.executor = executor
        self.config = config or AgentConfig()

    def run(
        self,
        user_input: str,
        **generation_kwargs: Any,
    ) -> AgentResult:
        if not isinstance(user_input, str):
            raise TypeError("user_input must be a string.")

        if not user_input.strip():
            raise ValueError("user_input must not be empty.")

        state = AgentState(input_text=user_input)

        for step_number in range(1, self.config.max_steps + 1):
            if state.finished:
                break

            if self._tool_call_count(state) >= self.config.max_tool_calls:
                state.error = "Maximum tool call limit reached."
                break

            step = AgentStep(
                step_number=step_number,
                input_text=user_input,
            )

            try:
                planner_response = self.planner.plan(
                    user_input,
                    history=state.messages,
                    **generation_kwargs,
                )

                step.model_output = planner_response.text

                parsed = self.parser.parse(planner_response.text)

                if parsed.final_answer is not None:
                    step.ended_at = self._now()
                    state.add_step(step)
                    state.finished = True
                    state.final_output = parsed.final_answer

                    state.messages.append({
                        "role": "assistant",
                        "content": parsed.final_answer,
                    })

                    break

                if parsed.tool_call is not None:
                    step.tool_call = parsed.tool_call

                    execution = self.executor.execute(
                        parsed.tool_call
                    )

                    step.tool_output = execution.output
                    step.error = execution.error
                    step.ended_at = self._now()

                    state.add_step(step)

                    state.messages.append({
                        "role": "assistant",
                        "content": planner_response.text,
                    })

                    observation = (
                        execution.output
                        if execution.success
                        else f"Tool error: {execution.error}"
                    )

                    state.messages.append({
                        "role": "tool",
                        "name": parsed.tool_call.tool_name,
                        "content": str(observation),
                    })

            except Exception as exc:
                step.error = f"{type(exc).__name__}: {exc}"
                step.ended_at = self._now()
                state.add_step(step)
                state.error = step.error
                break

        if not state.finished and state.error is None:
            state.error = "Maximum agent steps reached."

        return AgentResult(
            input_text=user_input,
            output=state.final_output,
            success=state.finished and state.error is None,
            steps=state.steps,
            error=state.error,
        )

    def _tool_call_count(self, state: AgentState) -> int:
        return sum(
            1
            for step in state.steps
            if step.tool_call is not None
        )

    @staticmethod
    def _now():
        from datetime import datetime, timezone

        return datetime.now(timezone.utc)