# Phase 5/6 gap-closure evidence

## Decision

**Conditional acceptance only.** Protected identity/RBAC and API object-level
checks are implemented and verified on SQLite. The mandatory batch is not
complete because isolated PostgreSQL, Qdrant, Redis, Docker Compose,
observability and restore drills could not run: Docker Desktop's Linux engine
was unavailable.

## Authorization coverage matrix

| Resource | Auth/RBAC | Tenant ownership | Evidence | Status |
|---|---|---|---|---|
| Chat | protected router + object check | metadata; legacy denied | SQLite two-tenant test | verified |
| RAG conversations/documents | protected router + object check | metadata; legacy denied | SQLite two-tenant test | verified |
| Jobs/events/cancel | protected router + owner check | local field / durable payload | focused API test | local verified |
| Evaluation/benchmark/experiment/regression/red-team submissions | protected router | tenant injected into durable payload | code path | partial |
| Operation results | protected router | tenant column; legacy denied | migration/repository tests | partial |
| Agent runs/trajectories | protected router | tenant metadata; legacy denied | code path | partial |
| Runs/traces/spans/events | protected router | legacy reads fail closed; producer propagation incomplete | code path | open |
| Datasets | protected router | partition absent | not verified | open |
| Documents/chunks/Qdrant | protected router | persistent vector partition absent | not verified | open |
| Artifacts/MLflow/Redis/reconciliation | protected router where exposed | producer-wide propagation incomplete | not verified | open |
| Auth/bootstrap/admin | JWT/API key/RBAC/revocation | membership checked | focused security suite | verified |

Python and browser execution remain disabled. URL validation is defensive, but
there is no enabled browser transport. Prometheus metrics and bounded labels
exist; Grafana provisioning files are present, but scrape/export verification
was blocked with Docker unavailable. OTel is optional and is not an
end-to-end worker trace proof.

SQLite forward migration reached `0009_phase5_resource_ownership (head)`.
Backup scripts emit version/schema/config/checksum metadata. PostgreSQL restore
verifies checksums and refuses ordinary target names. Qdrant restore verifies
artifacts and refuses overwrite; final recovery requires the pinned server
endpoint and mounted/uploaded snapshot.

## Exact manual requirements

1. Start Docker Desktop's Linux engine.
2. Create an ignored env file with `POSTGRES_PASSWORD` and a random
   `LLMOPS_AUTH_JWT_SECRET` (32+ chars).
3. Run `docker compose -f docker-compose.phase5-6.yml up -d --build`, then
   `docker compose -f docker-compose.phase5-6.yml exec api alembic upgrade head`.
4. Call `/api/v1/auth/bootstrap` exactly once before tenant data creation.
5. Run isolated PostgreSQL/Qdrant/Redis multi-tenant, deployment,
   observability and restore verification; do not use normal volumes.
