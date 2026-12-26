# Deployment

`docker-compose.phase5-6.yml` is an isolated deployment project for API, worker, Streamlit, PostgreSQL, Qdrant and Redis. It uses private backend networking, named volumes, non-root application images, health checks and JWT mode. Set `POSTGRES_PASSWORD` and a random `LLMOPS_AUTH_JWT_SECRET` in an ignored env file; no credentials are tracked.

Validate without changing the normal development stack with `docker compose -f docker-compose.phase5-6.yml config`. Start only when the image and resource budget are acceptable: `docker compose -f docker-compose.phase5-6.yml up -d --build`. Stop with the same file and `down` only for this isolated project; never remove named volumes during verification.

Normal application migration is explicit: `alembic upgrade head` against the intended `LLMOPS_DATABASE_URL`, after a backup and identity bootstrap decision. The compose API performs this only inside its explicitly isolated deployment database.
\n+The 2026-12-26 Phase 5/6 continuation is conditional. RAG object access and local/durable job ownership now have focused two-tenant SQLite evidence, and operation-result ownership has forward migration 0009. Docker Desktop's Linux engine was unavailable for PostgreSQL/Qdrant/Redis, Compose, observability and restore verification; see PHASE5_6_ACCEPTANCE.md.
