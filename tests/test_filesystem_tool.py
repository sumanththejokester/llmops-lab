from pathlib import Path

import pytest

from app.agent.filesystem_tool import FilesystemTool


def test_filesystem_workspace_is_created(tmp_path):
    workspace = tmp_path / "workspace"

    tool = FilesystemTool(workspace)

    assert workspace.exists()
    assert tool.workspace == workspace.resolve()


def test_write_and_read_file(tmp_path):
    tool = FilesystemTool(tmp_path)

    write_result = tool({
        "operation": "write",
        "path": "hello.txt",
        "content": "Hello LLMOps!",
    })

    assert write_result["success"] is True
    assert write_result["bytes_written"] > 0

    read_result = tool({
        "operation": "read",
        "path": "hello.txt",
    })

    assert read_result["success"] is True
    assert read_result["content"] == "Hello LLMOps!"


def test_write_creates_parent_directories(tmp_path):
    tool = FilesystemTool(tmp_path)

    result = tool({
        "operation": "write",
        "path": "nested/data/test.txt",
        "content": "test",
    })

    assert result["success"] is True
    assert (tmp_path / "nested" / "data" / "test.txt").exists()


def test_list_directory(tmp_path):
    tool = FilesystemTool(tmp_path)

    (tmp_path / "b.txt").write_text("b")
    (tmp_path / "a.txt").write_text("a")

    result = tool({
        "operation": "list",
        "path": ".",
    })

    assert result["success"] is True
    assert result["entries"] == ["a.txt", "b.txt"]


def test_exists(tmp_path):
    tool = FilesystemTool(tmp_path)

    (tmp_path / "test.txt").write_text("hello")

    result = tool({
        "operation": "exists",
        "path": "test.txt",
    })

    assert result["exists"] is True
    assert result["is_file"] is True
    assert result["is_directory"] is False


def test_read_missing_file(tmp_path):
    tool = FilesystemTool(tmp_path)

    with pytest.raises(FileNotFoundError, match="File not found"):
        tool({
            "operation": "read",
            "path": "missing.txt",
        })


def test_rejects_path_escape(tmp_path):
    tool = FilesystemTool(tmp_path)

    with pytest.raises(ValueError, match="inside the agent workspace"):
        tool({
            "operation": "read",
            "path": "../secret.txt",
        })


def test_rejects_absolute_path_outside_workspace(tmp_path):
    tool = FilesystemTool(tmp_path)

    outside_file = Path(tmp_path).parent / "outside.txt"

    with pytest.raises(ValueError, match="inside the agent workspace"):
        tool({
            "operation": "read",
            "path": str(outside_file),
        })


def test_rejects_unsupported_operation(tmp_path):
    tool = FilesystemTool(tmp_path)

    with pytest.raises(ValueError, match="Unsupported filesystem operation"):
        tool({
            "operation": "delete",
            "path": "test.txt",
        })


def test_requires_string_operation(tmp_path):
    tool = FilesystemTool(tmp_path)

    with pytest.raises(TypeError, match="operation"):
        tool({
            "operation": 123,
        })


def test_filesystem_read_has_size_limit(tmp_path):
    path = tmp_path / "large.txt"
    path.write_text("123456", encoding="utf-8")
    tool = FilesystemTool(tmp_path, max_file_bytes=5)

    with pytest.raises(ValueError, match="size limit"):
        tool({"operation": "read", "path": "large.txt"})


def test_filesystem_write_has_size_limit(tmp_path):
    tool = FilesystemTool(tmp_path, max_file_bytes=5)

    with pytest.raises(ValueError, match="size limit"):
        tool({"operation": "write", "path": "large.txt", "content": "123456"})
