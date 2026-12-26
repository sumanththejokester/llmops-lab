# Phase 5/6 gap-closure evidence

## Decision

**Conditional acceptance only.** Protected identity/RBAC and API object-level
checks are implemented and verified on SQLite, and isolated deployment,
migration, backup/restore and Redis recovery drills have run with synthetic
data. The batch remains incomplete because the repository-wide tenant matrix,
credentialed Prometheus scrape, isolated Python backend and browser/search
transport are not complete.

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
| Datasets | protected router + tenant-scoped SQL repository methods | tenant metadata; legacy denied in protected mode | SQLite repository negative test (`test_sql_conversation_and_dataset_repositories_fail_closed_across_tenants`) | verified for repository boundary; PostgreSQL matrix pending |
| Documents/chunks/Qdrant | protected router | Qdrant trusted tenant scope filters reads and rejects mismatched writes; document repository still needs API tenant threading | unit boundary plus isolated Qdrant restore | partial |
| Artifacts/MLflow/Redis/reconciliation | protected router where exposed | producer-wide propagation incomplete | not verified | open |
| Auth/bootstrap/admin | JWT/API key/RBAC/revocation | membership checked | focused security suite | verified |

Python and browser execution remain disabled. URL validation is defensive, but
there is no enabled browser transport. Prometheus metrics and bounded labels
exist; Prometheus/Grafana readiness and dashboard provisioning were verified,
but the target remained down because the API metrics endpoint requires
credentials and the static profile has no safe credential injection. OTel is
optional and is not an end-to-end worker trace proof.

SQLite forward migration reached `0009_phase5_resource_ownership (head)`.
Backup scripts emit version/schema/config/checksum metadata. Isolated
PostgreSQL restore verified the synthetic tenant; Qdrant snapshot recovery
verified the synthetic tenant payload; Redis restart recovery preserved a
coordination key. PostgreSQL restore verifies checksums and refuses ordinary
target names. Qdrant restore verifies artifacts and refuses overwrite.

## Actual infrastructure evidence

- Compose project `llmops-phase56`: API, worker, Streamlit, PostgreSQL, Qdrant
  and Redis started; API/dashboard were bound only to `127.0.0.1`.
- API live/readiness and Streamlit health returned 200. Authenticated bootstrap
  and model access passed. `alembic current` reported
  `0009_phase5_resource_ownership (head)`.
- PostgreSQL custom dump: 79,090 bytes, SHA-256
  `D0744EDD7C6606FC79D61A32EAAADA13CABB352F17E52B26BC70EECCC6A978DB`;
  isolated restore contained the synthetic tenant.
- Qdrant snapshot: 531,968 bytes, SHA-256
  `3322271699F0023F2091F55AF3558DA47B76A38F70F77F5690CFBD6DE7BB9582`;
  isolated collection recovery returned the synthetic tenant payload.
- Hosted CI run `51986292513` passed deterministic and Compose jobs.

## Exact manual requirements

1. Start Docker Desktop's Linux engine.
2. Create an ignored env file with `POSTGRES_PASSWORD` and a random
   `LLMOPS_AUTH_JWT_SECRET` (32+ chars).
3. Run `docker compose -f docker-compose.phase5-6.yml up -d --build`, then
   `docker compose -f docker-compose.phase5-6.yml exec api alembic upgrade head`.
4. Call `/api/v1/auth/bootstrap` exactly once before tenant data creation.
5. The isolated deployment and synthetic restore drills are complete. Run the
   remaining repository-wide tenant matrix and credentialed Prometheus scrape;
   do not use normal volumes.
