from types import SimpleNamespace

from app.dashboard.agent_data import summarize_agent_result


def test_summarize_agent_result():
    result = SimpleNamespace(
        input_text="What is 25 * 4?",
        output="100",
        success=True,
        error=None,
        steps=[],
        metadata={},
    )

    summary = summarize_agent_result(result)

    assert summary["success"] is True
    assert summary["output"] == "100"
    assert summary["steps"] == 0
    assert summary["tool_calls"] == 0
    assert summary["tool_failures"] == 0
    assert summary["completed"] is True


def test_summarize_failed_agent_result():
    result = SimpleNamespace(
        input_text="Calculate something",
        output=None,
        success=False,
        error="Tool execution failed",
        steps=[],
        metadata={},
    )

    summary = summarize_agent_result(result)

    assert summary["success"] is False
    assert summary["output"] is None
    assert summary["completed"] is False
    assert summary["error"] == "Tool execution failed"