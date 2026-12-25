from pathlib import Path


ROOT = Path(__file__).parents[1]


def test_local_startup_scripts_exist():
    for name in ("common.ps1", "setup.ps1", "start.ps1", "stop.ps1", "status.ps1"):
        assert (ROOT / "scripts" / name).is_file()


def test_example_contains_shared_backend_profile_keys():
    example = (ROOT / ".env.example").read_text(encoding="utf-8")
    for key in (
        "LLMOPS_DATABASE_URL=",
        "LLMOPS_PERSISTENCE_BACKEND=",
        "LLMOPS_VECTOR_BACKEND=",
        "LLMOPS_COORDINATION_BACKEND=",
        "LLMOPS_JOB_BACKEND=",
        "LLMOPS_EXECUTION_MODE=",
        "LLMOPS_API_BASE_URL=",
        "OLLAMA_HOST=",
    ):
        assert key in example


def test_local_runtime_and_credentials_are_ignored():
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert ".env" in ignored
    assert "data/" in ignored
    assert "logs/" in ignored
