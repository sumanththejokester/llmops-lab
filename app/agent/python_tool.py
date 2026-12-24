import io
import traceback
from contextlib import redirect_stdout
from typing import Any

from app.agent.base_tool import BaseTool


class PythonTool(BaseTool):
    name = "python"
    description = (
        "Execute Python code and return its output. "
        "Use this for calculations, data processing, and Python operations."
    )
    argument_schema = {
        "code": {
            "type": "string",
            "description": "Python code to execute.",
            "required": True,
        }
    }

    _safe_builtins = {
        "abs": abs,
        "all": all,
        "any": any,
        "bool": bool,
        "dict": dict,
        "enumerate": enumerate,
        "filter": filter,
        "float": float,
        "int": int,
        "len": len,
        "list": list,
        "map": map,
        "max": max,
        "min": min,
        "print": print,
        "range": range,
        "round": round,
        "set": set,
        "sorted": sorted,
        "str": str,
        "sum": sum,
        "tuple": tuple,
        "zip": zip,
    }

    def run(self, arguments: dict[str, Any]) -> Any:
        code = arguments.get("code")

        if not isinstance(code, str):
            raise TypeError("code must be a string.")

        code = code.strip()

        if not code:
            raise ValueError("code must not be empty.")

        stdout = io.StringIO()
        namespace: dict[str, Any] = {}

        try:
            with redirect_stdout(stdout):
                exec(
                    code,
                    {
                        "__builtins__": self._safe_builtins,
                    },
                    namespace,
                )
        except Exception as exc:
            return {
                "success": False,
                "stdout": stdout.getvalue(),
                "error": f"{type(exc).__name__}: {exc}",
            }

        return {
            "success": True,
            "stdout": stdout.getvalue(),
            "error": None,
        }