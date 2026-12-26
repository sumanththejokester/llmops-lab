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
    provider_cooldown_seconds: float = float(_env("PROVIDER_COOLDOWN_SECONDS", "2"))
    inference_max_concurrency: int = _env_int("INFERENCE_MAX_CONCURRENCY", 1)
    coordination_backend: str = _env("LLMOPS_COORDINATION_BACKEND", "local")
    redis_url: str = _env("LLMOPS_REDIS_URL", "redis://127.0.0.1:6379/0")
    redis_timeout: float = float(_env("LLMOPS_REDIS_TIMEOUT", "1.0"))
    coordination_namespace: str = _env("LLMOPS_COORDINATION_NAMESPACE", "llmops")
    inference_lease_seconds: float = float(_env("LLMOPS_INFERENCE_LEASE_SECONDS", "120"))
    coordination_failure_mode: str = _env("LLMOPS_COORDINATION_FAILURE_MODE", "fail_closed")
    embedding_cache_ttl_seconds: int = _env_int("LLMOPS_EMBEDDING_CACHE_TTL_SECONDS", 86400)
    retrieval_cache_ttl_seconds: int = _env_int("LLMOPS_RETRIEVAL_CACHE_TTL_SECONDS", 300)
    cache_lock_seconds: float = float(_env("LLMOPS_CACHE_LOCK_SECONDS", "30"))
    cache_lock_wait_seconds: float = float(_env("LLMOPS_CACHE_LOCK_WAIT_SECONDS", "10"))
    cache_failure_mode: str = _env("LLMOPS_CACHE_FAILURE_MODE", "compute_through")

    auth_mode: str = _env("LLMOPS_AUTH_MODE", "disabled")
    auth_jwt_secret: str | None = os.getenv("LLMOPS_AUTH_JWT_SECRET")
    auth_jwt_issuer: str = _env("LLMOPS_AUTH_JWT_ISSUER", "llmops-lab")
    auth_jwt_audience: str = _env("LLMOPS_AUTH_JWT_AUDIENCE", "llmops-api")
    auth_access_ttl_seconds: int = _env_int("LLMOPS_AUTH_ACCESS_TTL_SECONDS", 900)
    auth_api_key_ttl_days: int = _env_int("LLMOPS_AUTH_API_KEY_TTL_DAYS", 90)
    auth_max_login_attempts: int = _env_int("LLMOPS_AUTH_MAX_LOGIN_ATTEMPTS", 5)
    auth_request_max_bytes: int = _env_int("LLMOPS_AUTH_REQUEST_MAX_BYTES", 10 * 1024 * 1024)
    cors_allowed_origins: str = _env("LLMOPS_CORS_ALLOWED_ORIGINS", "http://127.0.0.1:8501,http://localhost:8501")

    # Authentication is deliberately opt-in for existing lightweight local
    # workflows. Protected deployments must provide a signing secret.
    auth_mode: str = _env("LLMOPS_AUTH_MODE", "disabled")
    auth_jwt_secret: str | None = os.getenv("LLMOPS_AUTH_JWT_SECRET")
    auth_jwt_issuer: str = _env("LLMOPS_AUTH_JWT_ISSUER", "llmops-lab")
    auth_jwt_audience: str = _env("LLMOPS_AUTH_JWT_AUDIENCE", "llmops-api")
    auth_access_ttl_seconds: int = _env_int("LLMOPS_AUTH_ACCESS_TTL_SECONDS", 900)
    auth_api_key_ttl_days: int = _env_int("LLMOPS_AUTH_API_KEY_TTL_DAYS", 90)
    auth_max_login_attempts: int = _env_int("LLMOPS_AUTH_MAX_LOGIN_ATTEMPTS", 5)
    auth_request_max_bytes: int = _env_int("LLMOPS_AUTH_REQUEST_MAX_BYTES", 10 * 1024 * 1024)
    cors_allowed_origins: str = _env("LLMOPS_CORS_ALLOWED_ORIGINS", "http://127.0.0.1:8501,http://localhost:8501")

    job_backend: str = _env("LLMOPS_JOB_BACKEND", "local")
    job_poll_interval_seconds: float = float(_env("LLMOPS_JOB_POLL_INTERVAL_SECONDS", "0.25"))
    job_lease_seconds: float = float(_env("LLMOPS_JOB_LEASE_SECONDS", "30"))
    job_heartbeat_seconds: float = float(_env("LLMOPS_JOB_HEARTBEAT_SECONDS", "5"))
    job_max_attempts: int = _env_int("LLMOPS_JOB_MAX_ATTEMPTS", 3)
    job_worker_concurrency: int = _env_int("LLMOPS_JOB_WORKER_CONCURRENCY", 1)
    job_max_queue: int = _env_int("LLMOPS_JOB_MAX_QUEUE", 100)
    job_retry_base_seconds: float = float(_env("LLMOPS_JOB_RETRY_BASE_SECONDS", "1"))
    job_retry_max_seconds: float = float(_env("LLMOPS_JOB_RETRY_MAX_SECONDS", "60"))
    job_event_retention: int = _env_int("LLMOPS_JOB_EVENT_RETENTION", 500)
    job_payload_max_bytes: int = _env_int("LLMOPS_JOB_PAYLOAD_MAX_BYTES", 1_000_000)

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
