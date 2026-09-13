from dataclasses import dataclass

from app.agent.models import ToolCall


@dataclass(frozen=True)
class SafetyDecision:
    allowed: bool
    reason: str


class AgentSafety:
    def __init__(
        self,
        allowed_tools: set[str] | None = None,
        blocked_tools: set[str] | None = None,
    ):
        self.allowed_tools = allowed_tools
        self.blocked_tools = blocked_tools or set()

    def check_tool_call(self, tool_call: ToolCall) -> SafetyDecision:
        tool_name = tool_call.tool_name

        if tool_name in self.blocked_tools:
            return SafetyDecision(
                allowed=False,
                reason=f"Tool is blocked: {tool_name}",
            )

        if (
            self.allowed_tools is not None
            and tool_name not in self.allowed_tools
        ):
            return SafetyDecision(
                allowed=False,
                reason=f"Tool is not allowed: {tool_name}",
            )

        return SafetyDecision(
            allowed=True,
            reason="Tool call allowed.",
        )