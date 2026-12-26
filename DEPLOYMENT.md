# Deployment

`docker-compose.phase5-6.yml` is an isolated deployment project for API, worker, Streamlit, PostgreSQL, Qdrant and Redis. It uses private backend networking, named volumes, non-root application images, health checks and JWT mode. Set `POSTGRES_PASSWORD` and a random `LLMOPS_AUTH_JWT_SECRET` in an ignored env file; no credentials are tracked.

Validate without changing the normal development stack with `docker compose -f docker-compose.phase5-6.yml config`. Start only when the image and resource budget are acceptable: `docker compose -f docker-compose.phase5-6.yml up -d --build`. Stop with the same file and `down` only for this isolated project; never remove named volumes during verification.

Normal application migration is explicit: `alembic upgrade head` against the intended `LLMOPS_DATABASE_URL`, after a backup and identity bootstrap decision. The compose API performs this only inside its explicitly isolated deployment database.
## Verified isolated deployment (2026-12-26)

Use synthetic values only:

```powershell
$env:POSTGRES_PASSWORD = 'ci-only-postgres-password'
$env:LLMOPS_AUTH_JWT_SECRET = ('x' * 48)
docker compose -p llmops-phase56 -f docker-compose.phase5-6.yml build api worker dashboard
docker compose -p llmops-phase56 -f docker-compose.phase5-6.yml up -d
```

Observed: all six services were running; API and dashboard were bound only to
127.0.0.1, `/health/live` and `/health/ready` returned 200, the worker stayed
running, and `alembic current` reported `0009_phase5_resource_ownership`.
The deployment fix includes explicit API/worker entrypoints, a writable
non-root `/app/data`, and a non-internal backend network because Docker Desktop
does not publish ports from an `internal` network. Production deployments must
add egress policy/firewall controls appropriate to their environment.
Hosted CI run `51986292513` also passed the deterministic dependency/security gate and Compose configuration validation. Deployment acceptance remains conditional on the open tenant and observability items in `PHASE5_6_ACCEPTANCE.md`.
