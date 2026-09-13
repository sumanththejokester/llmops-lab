from app.agent.models import ToolCall
from app.agent.safety import AgentSafety


def test_tool_call_allowed_by_default():
    safety = AgentSafety()

    decision = safety.check_tool_call(
        ToolCall(tool_name="calculator")
    )

    assert decision.allowed is True
    assert "allowed" in decision.reason.lower()


def test_allowed_tools_restricts_access():
    safety = AgentSafety(
        allowed_tools={"calculator", "filesystem"}
    )

    allowed = safety.check_tool_call(
        ToolCall(tool_name="calculator")
    )

    blocked = safety.check_tool_call(
        ToolCall(tool_name="python")
    )

    assert allowed.allowed is True
    assert blocked.allowed is False


def test_blocked_tool_is_rejected():
    safety = AgentSafety(
        blocked_tools={"python"}
    )

    decision = safety.check_tool_call(
        ToolCall(tool_name="python")
    )

    assert decision.allowed is False
    assert "blocked" in decision.reason.lower()


def test_unlisted_tool_is_rejected():
    safety = AgentSafety(
        allowed_tools={"calculator"}
    )

    decision = safety.check_tool_call(
        ToolCall(tool_name="browser")
    )

    assert decision.allowed is False
    assert "not allowed" in decision.reason.lower()


def test_allowed_tool_takes_precedence_over_other_tools():
    safety = AgentSafety(
        allowed_tools={"calculator", "python"},
        blocked_tools={"filesystem"},
    )

    calculator = safety.check_tool_call(
        ToolCall(tool_name="calculator")
    )

    filesystem = safety.check_tool_call(
        ToolCall(tool_name="filesystem")
    )

    assert calculator.allowed is True
    assert filesystem.allowed is False