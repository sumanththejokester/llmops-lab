from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError
from typing import Any

from app.agent.models import ToolCall
from app.agent.registry import ToolRegistry
from app.agent.safety import AgentSafety


@dataclass(frozen=True)
class ToolExecutionResult:
    success: bool
    tool_name: str
    output: Any = None
    error: str | None = None


class AgentExecutor:
    def __init__(
        self,
        tool_registry: ToolRegistry,
        safety: AgentSafety | None = None,
        max_output_chars: int = 10_000,
        timeout_seconds: float | None = None,
        tools_enabled: bool = True,
    ):
        self.tool_registry = tool_registry
        self.safety = safety or AgentSafety()
        self.max_output_chars = max_output_chars
        self.timeout_seconds = timeout_seconds
        self.tools_enabled = tools_enabled

        if max_output_chars <= 0:
            raise ValueError(
                "max_output_chars must be greater than 0."
            )

        if timeout_seconds is not None and timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be greater than 0.")

    def execute(self, tool_call: ToolCall) -> ToolExecutionResult:
        if not self.tools_enabled:
            return ToolExecutionResult(
                success=False,
                tool_name=tool_call.tool_name,
                error="Tool execution is disabled for this agent.",
            )

        decision = self.safety.check_tool_call(tool_call)

        if not decision.allowed:
            return ToolExecutionResult(
                success=False,
                tool_name=tool_call.tool_name,
                error=decision.reason,
            )

        if not self.tool_registry.has(tool_call.tool_name):
            return ToolExecutionResult(
                success=False,
                tool_name=tool_call.tool_name,
                error=f"Unknown tool: {tool_call.tool_name}",
            )

        tool = self.tool_registry.get(tool_call.tool_name)

        try:
            if self.timeout_seconds is None:
                output = tool(tool_call.arguments)
            else:
                pool = ThreadPoolExecutor(max_workers=1)
                future = pool.submit(tool, tool_call.arguments)
                try:
                    output = future.result(timeout=self.timeout_seconds)
                except FutureTimeoutError:
                    future.cancel()
                    return ToolExecutionResult(
                        success=False,
                        tool_name=tool_call.tool_name,
                        error=(
                            f"Tool timed out after {self.timeout_seconds:.1f}s; "
                            "the underlying operation may still be running."
                        ),
                    )
                finally:
                    pool.shutdown(wait=False, cancel_futures=True)
            output = self._limit_output(output)

            return ToolExecutionResult(
                success=True,
                tool_name=tool_call.tool_name,
                output=output,
            )

        except Exception as exc:
            return ToolExecutionResult(
                success=False,
                tool_name=tool_call.tool_name,
                error=f"{type(exc).__name__}: {exc}",
            )

    def _limit_output(self, output: Any) -> Any:
        if isinstance(output, str):
            return output[:self.max_output_chars]

        if isinstance(output, dict):
            limited = {}

            for key, value in output.items():
                if isinstance(value, str):
                    limited[key] = value[:self.max_output_chars]
                else:
                    limited[key] = value

            return limited

        return output
