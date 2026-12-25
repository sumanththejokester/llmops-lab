import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


load_dotenv()


def _env(name: str, default: str) -> str:
    value = os.getenv(name)
    return value if value else default


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer.") from exc


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"{name} must be a boolean.")


@dataclass(frozen=True)
class Settings:
    default_provider: str = _env("LLM_DEFAULT_PROVIDER", "ollama")
    default_model: str = _env("LLM_DEFAULT_MODEL", "qwen3:4b")

    ollama_host: str = _env("OLLAMA_HOST", "http://localhost:11434")

    openrouter_api_key: str | None = os.getenv("OPENROUTER_API_KEY")
    openrouter_base_url: str = _env(
        "OPENROUTER_BASE_URL",
        "https://openrouter.ai/api/v1",
    )

    groq_api_key: str | None = os.getenv("GROQ_API_KEY")
    groq_base_url: str = _env(
        "GROQ_BASE_URL",
        "https://api.groq.com/openai/v1",
    )
    groq_free_eligibility_verified: bool = _env_bool(
        "GROQ_FREE_ELIGIBILITY_VERIFIED",
        False,
    )
    openrouter_free_eligibility_verified: bool = _env_bool(
        "OPENROUTER_FREE_ELIGIBILITY_VERIFIED",
        False,
    )

    openrouter_requests_per_minute: int = _env_int(
        "OPENROUTER_REQUESTS_PER_MINUTE",
        20,
    )
    openrouter_requests_per_day: int = _env_int(
        "OPENROUTER_REQUESTS_PER_DAY",
        50,
    )
    rate_limit_max_wait_seconds: float = float(
        _env("RATE_LIMIT_MAX_WAIT_SECONDS", "5")
    )
    provider_max_retries: int = _env_int("PROVIDER_MAX_RETRIES", 2)
    inference_max_concurrency: int = _env_int("INFERENCE_MAX_CONCURRENCY", 1)

    run_log_path: str = _env("RUN_LOG_PATH", "data/runs/runs.jsonl")

    # Persistence is explicit: PostgreSQL failures are never hidden by a
    # fallback to the local adapters.
    persistence_backend: str = _env("LLMOPS_PERSISTENCE_BACKEND", "file")
    database_url: str = _env(
        "LLMOPS_DATABASE_URL", "postgresql+psycopg://llmops:llmops_dev@localhost:5432/llmops"
    )
    database_connect_timeout: int = _env_int("LLMOPS_DATABASE_CONNECT_TIMEOUT", 5)
    database_pool_size: int = _env_int("LLMOPS_DATABASE_POOL_SIZE", 5)
    database_max_overflow: int = _env_int("LLMOPS_DATABASE_MAX_OVERFLOW", 10)
    database_pool_pre_ping: bool = _env_bool("LLMOPS_DATABASE_POOL_PRE_PING", True)

    vector_backend: str = _env("LLMOPS_VECTOR_BACKEND", "memory")
    qdrant_url: str = _env("LLMOPS_QDRANT_URL", "http://127.0.0.1:6333")
    qdrant_collection: str = _env("LLMOPS_QDRANT_COLLECTION", "llmops_chunks")
    qdrant_timeout: int = _env_int("LLMOPS_QDRANT_TIMEOUT", 5)
    qdrant_hnsw_m: int = _env_int("LLMOPS_QDRANT_HNSW_M", 16)
    qdrant_hnsw_ef_construct: int = _env_int("LLMOPS_QDRANT_HNSW_EF_CONSTRUCT", 100)
    embedding_model_version: str = _env("LLMOPS_EMBEDDING_MODEL_VERSION", "v1")

    project_root: Path = Path(".")


settings = Settings()
