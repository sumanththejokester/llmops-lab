from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ToolPolicyDecision:
    allowed: bool
    reason: str | None = None


TOOL_RISK = {"calculator": "low", "filesystem": "medium", "python": "critical", "browser": "high"}


def authorize_tool(*, role: str, tool_name: str, configured: bool, explicit_tools: set[str] | None = None) -> ToolPolicyDecision:
    if not configured:
        return ToolPolicyDecision(False, "Tool is not configured by the server.")
    if explicit_tools is not None and tool_name not in explicit_tools:
        return ToolPolicyDecision(False, "Tool is not enabled for this execution.")
    if tool_name in {"python", "browser"}:
        return ToolPolicyDecision(False, f"{tool_name} execution is disabled pending an isolated backend.")
    if role == "viewer":
        return ToolPolicyDecision(False, "Viewer role cannot execute tools.")
    return ToolPolicyDecision(True)
