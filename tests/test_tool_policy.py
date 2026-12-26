from app.security.tool_policy import authorize_tool


def test_high_risk_tools_fail_closed_without_isolated_backend():
    assert not authorize_tool(role="administrator", tool_name="python", configured=True).allowed
    assert not authorize_tool(role="administrator", tool_name="browser", configured=True).allowed
    assert authorize_tool(role="user", tool_name="calculator", configured=True).allowed
    assert not authorize_tool(role="viewer", tool_name="calculator", configured=True).allowed
