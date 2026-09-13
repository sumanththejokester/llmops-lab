from pathlib import Path
from typing import Any

from app.agent.base_tool import BaseTool


class FilesystemTool(BaseTool):
    name = "filesystem"
    description = (
        "Read, write, list, and inspect files within the configured "
        "agent workspace."
    )

    def __init__(self, workspace: str | Path = "data/agent_workspace"):
        self.workspace = Path(workspace).resolve()
        self.workspace.mkdir(parents=True, exist_ok=True)

    def run(self, arguments: dict[str, Any]) -> Any:
        operation = arguments.get("operation")

        if not isinstance(operation, str):
            raise TypeError("operation must be a string.")

        if operation == "read":
            return self._read(arguments)

        if operation == "write":
            return self._write(arguments)

        if operation == "list":
            return self._list(arguments)

        if operation == "exists":
            return self._exists(arguments)

        raise ValueError(
            f"Unsupported filesystem operation: {operation}"
        )

    def _resolve_path(self, path: str) -> Path:
        if not isinstance(path, str):
            raise TypeError("path must be a string.")

        target = (self.workspace / path).resolve()

        try:
            target.relative_to(self.workspace)
        except ValueError:
            raise ValueError(
                "Path must remain inside the agent workspace."
            )

        return target

    def _read(self, arguments: dict[str, Any]) -> dict[str, Any]:
        path = self._resolve_path(arguments.get("path"))

        if not path.exists():
            raise FileNotFoundError(f"File not found: {arguments.get('path')}")

        if not path.is_file():
            raise ValueError("Path is not a file.")

        return {
            "success": True,
            "path": str(path.relative_to(self.workspace)),
            "content": path.read_text(encoding="utf-8"),
        }

    def _write(self, arguments: dict[str, Any]) -> dict[str, Any]:
        path = self._resolve_path(arguments.get("path"))
        content = arguments.get("content")

        if not isinstance(content, str):
            raise TypeError("content must be a string.")

        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

        return {
            "success": True,
            "path": str(path.relative_to(self.workspace)),
            "bytes_written": len(content.encode("utf-8")),
        }

    def _list(self, arguments: dict[str, Any]) -> dict[str, Any]:
        path = self._resolve_path(arguments.get("path", "."))

        if not path.exists():
            raise FileNotFoundError(
                f"Directory not found: {arguments.get('path', '.')}"
            )

        if not path.is_dir():
            raise ValueError("Path is not a directory.")

        entries = sorted(
            entry.name
            for entry in path.iterdir()
        )

        return {
            "success": True,
            "path": str(path.relative_to(self.workspace)),
            "entries": entries,
        }

    def _exists(self, arguments: dict[str, Any]) -> dict[str, Any]:
        path = self._resolve_path(arguments.get("path"))

        return {
            "success": True,
            "path": str(path.relative_to(self.workspace)),
            "exists": path.exists(),
            "is_file": path.is_file(),
            "is_directory": path.is_dir(),
        }