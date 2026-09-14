from app.evaluation.expected_trajectory import (
    ExpectedToolCall,
    ExpectedTrajectory,
)


def test_expected_trajectory():
    expected = ExpectedTrajectory(
        expected_output="1000",
        expected_tools=[
            ExpectedToolCall(
                tool_name="calculator",
                arguments={"expression": "125 * 8"},
            )
        ],
        max_steps=3,
    )

    assert expected.expected_output == "1000"
    assert len(expected.expected_tools) == 1
    assert expected.expected_tools[0].tool_name == "calculator"
    assert expected.max_steps == 3


def test_expected_trajectory_can_have_no_tools():
    expected = ExpectedTrajectory(
        expected_output="Paris",
    )

    assert expected.expected_output == "Paris"
    assert expected.expected_tools == []
    assert expected.max_steps is None