import ast
import operator
from typing import Any

from app.agent.base_tool import BaseTool


class CalculatorTool(BaseTool):
    name = "calculator"
    description = (
        "Evaluate basic mathematical expressions using numbers, "
        "arithmetic operators, and parentheses."
    )
    argument_schema = {
        "expression": {
            "type": "string",
            "description": "Mathematical expression to evaluate.",
            "required": True,
        }
    }

    _operators = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Pow: operator.pow,
        ast.Mod: operator.mod,
        ast.USub: operator.neg,
        ast.UAdd: operator.pos,
    }
    _max_expression_length = 512
    _max_power = 1_000_000

    def run(self, arguments: dict[str, Any]) -> Any:
        expression = arguments.get("expression")

        if not isinstance(expression, str):
            raise TypeError("expression must be a string.")

        expression = expression.strip()

        if not expression:
            raise ValueError("expression must not be empty.")

        if len(expression) > self._max_expression_length:
            raise ValueError("expression exceeds the maximum length.")

        tree = ast.parse(expression, mode="eval")

        return self._evaluate(tree.body)

    def _evaluate(self, node: ast.AST) -> float | int:
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float)) and not isinstance(
                node.value, bool
            ):
                return node.value

            raise ValueError("Only numeric constants are allowed.")

        if isinstance(node, ast.BinOp):
            operator_fn = self._operators.get(type(node.op))

            if operator_fn is None:
                raise ValueError(
                    f"Unsupported operator: {type(node.op).__name__}"
                )

            left = self._evaluate(node.left)
            right = self._evaluate(node.right)

            if isinstance(node.op, ast.Pow) and (
                abs(left) > self._max_power or abs(right) > 100
            ):
                raise ValueError("Exponent is too large.")

            return operator_fn(left, right)

        if isinstance(node, ast.UnaryOp):
            operator_fn = self._operators.get(type(node.op))

            if operator_fn is None:
                raise ValueError(
                    f"Unsupported unary operator: {type(node.op).__name__}"
                )

            operand = self._evaluate(node.operand)

            return operator_fn(operand)

        raise ValueError(
            f"Unsupported expression: {type(node).__name__}"
        )
