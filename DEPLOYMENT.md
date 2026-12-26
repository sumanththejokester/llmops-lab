# Deployment

`docker-compose.phase5-6.yml` is an isolated deployment project for API, worker, Streamlit, PostgreSQL, Qdrant and Redis. It uses private backend networking, named volumes, non-root application images, health checks and JWT mode. Set `POSTGRES_PASSWORD` and a random `LLMOPS_AUTH_JWT_SECRET` in an ignored env file; no credentials are tracked.

Validate without changing the normal development stack with `docker compose -f docker-compose.phase5-6.yml config`. Start only when the image and resource budget are acceptable: `docker compose -f docker-compose.phase5-6.yml up -d --build`. Stop with the same file and `down` only for this isolated project; never remove named volumes during verification.

Normal application migration is explicit: `alembic upgrade head` against the intended `LLMOPS_DATABASE_URL`, after a backup and identity bootstrap decision. The compose API performs this only inside its explicitly isolated deployment database.
