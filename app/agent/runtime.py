from typing import Any, Callable
import time
import uuid

from app.agent.config import AgentConfig
from app.agent.executor import AgentExecutor, ToolExecutionResult
from app.agent.models import AgentResult, AgentState, AgentStep, ToolCall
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
        *,
        initial_state: dict[str, Any] | None = None,
        on_step: Callable[[AgentState], None] | None = None,
        cancelled: Callable[[], bool] | None = None,
        agent_run_id: str | None = None,
        agent_trace_id: str | None = None,
        conversation_id: str | None = None,
        **generation_kwargs: Any,
    ) -> AgentResult:
        if not isinstance(user_input, str):
            raise TypeError("user_input must be a string.")

        if not user_input.strip():
            raise ValueError("user_input must not be empty.")

        state = self._restore_state(user_input, initial_state)
        agent_run_id = agent_run_id or str(uuid.uuid4())
        agent_trace_id = agent_trace_id or str(uuid.uuid4())
        started = time.monotonic()
        response_model: str | None = None
        response_provider: str | None = None
        requested_model: str | None = generation_kwargs.get("model")
        actual_model: str | None = None
        finish_reason = None
        usage = None
        last_generation_run_id: str | None = None
        last_generation_trace_id: str | None = None

        for step_number in range(len(state.steps) + 1, self.config.max_steps + 1):
            if state.finished:
                break

            if cancelled is not None and cancelled():
                state.error = "Agent execution cancelled at a safe step boundary."
                state.metadata["cancelled"] = True
                break

            if time.monotonic() - started >= self.config.timeout_seconds:
                state.error = (
                    f"Agent execution exceeded {self.config.timeout_seconds:.1f}s; "
                    "the current operation was not forcibly terminated."
                )
                break

            step = AgentStep(
                step_number=step_number,
                input_text=user_input,
            )

            try:
                planner_response = self.planner.plan(
                    user_input,
                    history=state.messages,
                    _parent_run_id=agent_run_id,
                    _parent_trace_id=agent_trace_id,
                    **generation_kwargs,
                )

                response_model = planner_response.metadata.get("model")
                requested_model = planner_response.metadata.get("requested_model", requested_model)
                actual_model = planner_response.metadata.get("actual_model", response_model)
                response_provider = planner_response.metadata.get("provider")
                finish_reason = planner_response.metadata.get("finish_reason")
                usage = planner_response.metadata.get("usage")
                last_generation_run_id = planner_response.metadata.get("run_id")
                last_generation_trace_id = planner_response.metadata.get("trace_id")
                step.metadata.update(
                    {
                        "agent_run_id": agent_run_id,
                        "agent_trace_id": agent_trace_id,
                        "generation_run_id": last_generation_run_id,
                        "generation_trace_id": last_generation_trace_id,
                        "requested_model": requested_model,
                        "actual_model": actual_model,
                        "finish_reason": finish_reason,
                        "usage": usage,
                    }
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

                    if on_step is not None:
                        on_step(state)

                    break

                if parsed.tool_call is not None:
                    if self._tool_call_count(state) >= self.config.max_tool_calls:
                        step.error = "Maximum tool call limit reached."
                        step.ended_at = self._now()
                        state.add_step(step)
                        state.error = step.error
                        break

                    step.tool_call = ToolCall(
                        tool_name=parsed.tool_call.tool_name,
                        arguments=parsed.tool_call.arguments,
                        call_id=parsed.tool_call.call_id or f"{agent_run_id}:step:{step_number}",
                    )

                    if not self.config.tools_enabled:
                        execution = ToolExecutionResult(
                            success=False,
                            tool_name=step.tool_call.tool_name,
                            error="Tool execution is disabled for this agent.",
                        )
                    else:
                        execution = self.executor.execute(
                            step.tool_call
                        )

                    step.tool_output = execution.output
                    step.error = execution.error
                    step.ended_at = self._now()

                    state.add_step(step)

                    state.messages.append({
                        "role": "assistant",
                        "content": planner_response.text,
                    })

                    if on_step is not None:
                        on_step(state)

                    if cancelled is not None and cancelled():
                        state.error = "Agent execution cancelled between tool calls."
                        state.metadata["cancelled"] = True
                        break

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
            model=response_model,
            provider=response_provider,
            run_id=agent_run_id,
            trace_id=agent_trace_id,
            steps=state.steps,
            error=state.error,
            metadata={
                "agent_run_id": agent_run_id,
                "agent_trace_id": agent_trace_id,
                "last_generation_run_id": last_generation_run_id,
                "last_generation_trace_id": last_generation_trace_id,
                "duration_ms": (time.monotonic() - started) * 1000,
                "checkpoint_version": 1,
                "agent_config": {
                    "max_steps": self.config.max_steps,
                    "max_tool_calls": self.config.max_tool_calls,
                    "timeout_seconds": self.config.timeout_seconds,
                    "tools_enabled": self.config.tools_enabled,
                    "max_tool_output_chars": self.config.max_tool_output_chars,
                },
                "enabled_tools": self.executor.tool_registry.list(),
                "cancelled": bool(state.metadata.get("cancelled")),
                "conversation_id": conversation_id,
                "requested_model": requested_model,
                "actual_model": actual_model or response_model,
                "finish_reason": finish_reason,
                "usage": usage,
            },
        )

    @staticmethod
    def _restore_state(user_input: str, snapshot: dict[str, Any] | None) -> AgentState:
        if not snapshot:
            return AgentState(input_text=user_input)
        if snapshot.get("input_text") != user_input:
            raise ValueError("Agent checkpoint input does not match the submitted task.")
        state = AgentState(
            input_text=user_input,
            messages=list(snapshot.get("messages", [])),
            finished=bool(snapshot.get("finished", False)),
            final_output=snapshot.get("final_output"),
            error=snapshot.get("error"),
            metadata=dict(snapshot.get("metadata", {})),
        )
        for raw in snapshot.get("steps", []):
            tool = raw.get("tool_call")
            state.steps.append(AgentStep(
                step_number=int(raw["step_number"]),
                input_text=raw.get("input_text"),
                model_output=raw.get("model_output"),
                tool_call=ToolCall(**tool) if tool else None,
                tool_output=raw.get("tool_output"),
                error=raw.get("error"),
                started_at=AgentRuntime._parse_datetime(raw.get("started_at")),
                ended_at=AgentRuntime._parse_datetime(raw.get("ended_at")) if raw.get("ended_at") else None,
                metadata=dict(raw.get("metadata", {})),
            ))
        return state

    @staticmethod
    def _parse_datetime(value):
        from datetime import datetime, timezone
        if isinstance(value, datetime):
            return value
        if value:
            return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return datetime.now(timezone.utc)

    @staticmethod
    def snapshot(state: AgentState) -> dict[str, Any]:
        return {
            "input_text": state.input_text,
            "messages": state.messages,
            "finished": state.finished,
            "final_output": state.final_output,
            "error": state.error,
            "metadata": state.metadata,
            "steps": [{
                "step_number": step.step_number,
                "input_text": step.input_text,
                "model_output": step.model_output,
                "tool_call": ({"tool_name": step.tool_call.tool_name, "arguments": step.tool_call.arguments, "call_id": step.tool_call.call_id} if step.tool_call else None),
                "tool_output": step.tool_output,
                "error": step.error,
                "started_at": step.started_at.isoformat(),
                "ended_at": step.ended_at.isoformat() if step.ended_at else None,
                "metadata": step.metadata,
            } for step in state.steps],
        }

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
