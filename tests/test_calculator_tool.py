import pytest

from app.agent.calculator import CalculatorTool


def test_calculator_basic_addition():
    tool = CalculatorTool()

    assert tool({"expression": "2 + 3"}) == 5


def test_calculator_complex_expression():
    tool = CalculatorTool()

    assert tool({"expression": "(10 + 5) * 2 - 4"}) == 26


def test_calculator_division():
    tool = CalculatorTool()

    assert tool({"expression": "10 / 4"}) == 2.5


def test_calculator_power():
    tool = CalculatorTool()

    assert tool({"expression": "2 ** 3"}) == 8


def test_calculator_modulo():
    tool = CalculatorTool()

    assert tool({"expression": "10 % 3"}) == 1


def test_calculator_negative_numbers():
    tool = CalculatorTool()

    assert tool({"expression": "-5 + 2"}) == -3


def test_calculator_requires_expression():
    tool = CalculatorTool()

    with pytest.raises(ValueError, match="expression"):
        tool({"expression": ""})


def test_calculator_requires_string():
    tool = CalculatorTool()

    with pytest.raises(TypeError, match="string"):
        tool({"expression": 123})


def test_calculator_rejects_function_calls():
    tool = CalculatorTool()

    with pytest.raises(ValueError, match="Unsupported expression"):
        tool({"expression": "print(123)"})


def test_calculator_rejects_names():
    tool = CalculatorTool()

    with pytest.raises(ValueError, match="Unsupported expression"):
        tool({"expression": "x + 1"})


def test_calculator_rejects_boolean():
    tool = CalculatorTool()

    with pytest.raises(ValueError, match="numeric"):
        tool({"expression": "True"})


def test_calculator_rejects_unsupported_operator():
    tool = CalculatorTool()

    with pytest.raises(ValueError, match="Unsupported operator"):
        tool({"expression": "2 << 1"})


def test_calculator_rejects_excessive_expression_length():
    tool = CalculatorTool()

    with pytest.raises(ValueError, match="maximum length"):
        tool({"expression": "1" * 513})


def test_calculator_rejects_excessive_exponent():
    tool = CalculatorTool()

    with pytest.raises(ValueError, match="Exponent"):
        tool({"expression": "2 ** 101"})
