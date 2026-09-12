from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    default_provider: str = "ollama"
    default_model: str = "qwen3:4b"

    ollama_host: str = "http://localhost:11434"

    run_log_path: str = "data/runs/runs.jsonl"

    project_root: Path = Path(".")


settings = Settings()