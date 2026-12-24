from pathlib import Path
from typing import Any

from app.agent.base_tool import BaseTool


class FilesystemTool(BaseTool):
    name = "filesystem"
    description = (
        "Read, write, list, and inspect files within the configured "
        "agent workspace."
    )
    argument_schema = {
        "operation": {
            "type": "string",
            "description": "Filesystem operation: read, write, list, or exists.",
            "required": True,
        },
        "path": {
            "type": "string",
            "description": "Path relative to the agent workspace.",
            "required": False,
        },
        "content": {
            "type": "string",
            "description": "Content to write when using the write operation.",
            "required": False,
        },
    }

    def __init__(
        self,
        workspace: str | Path = "data/agent_workspace",
        max_file_bytes: int = 1_000_000,
    ):
        if max_file_bytes <= 0:
            raise ValueError("max_file_bytes must be greater than 0.")
        self.workspace = Path(workspace).resolve()
        self.max_file_bytes = max_file_bytes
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

        if target != self.workspace and (
            target.is_symlink()
            or (hasattr(target, "is_junction") and target.is_junction())
        ):
            raise ValueError("Symbolic links and junctions are not allowed.")

        return target

    def _read(self, arguments: dict[str, Any]) -> dict[str, Any]:
        path = self._resolve_path(arguments.get("path"))

        if not path.exists():
            raise FileNotFoundError(f"File not found: {arguments.get('path')}")

        if not path.is_file():
            raise ValueError("Path is not a file.")

        if path.stat().st_size > self.max_file_bytes:
            raise ValueError("File exceeds the configured size limit.")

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

        if len(content.encode("utf-8")) > self.max_file_bytes:
            raise ValueError("Content exceeds the configured size limit.")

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
