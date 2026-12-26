# LLMOps Lab final acceptance checkpoint

Evidence date: 2026-12-26. Decision: **conditional release candidate, not a
production release**. The protected deployment has working identity/RBAC,
non-root isolated Compose, durable job/checkpoint infrastructure, backup and
restore drills, and deterministic application coverage. Mandatory release
gates remain open where the evidence is incomplete or externally blocked.

## Phase matrix

| Area | Decision | Evidence |
|---|---|---|
| Foundation, gateway, routing, chat and RAG | Implemented / deterministic verified | Existing full suite and provider contract tests |
| Agents, tools, evaluation, benchmark, experiment, regression and red team | Implemented with bounded safety; Python/browser unavailable | Existing deterministic suites; Python remains disabled |
| Phase 4 persistence/workers/checkpoints | Implemented for defined safe-boundary guarantees | Existing Phase 4E acceptance and worker crash evidence |
| Authentication/RBAC | Verified in protected integration scope | JWT bootstrap, revocation and authorization tests |
| Tenant isolation | Partial; not a release gate pass | Chat/dataset repository negative tests pass; Qdrant trusted scope added; complete PostgreSQL/Qdrant/Redis matrix remains open |
| Deployment/backup/restore | Verified for isolated synthetic drills | API/worker/dashboard/PostgreSQL/Qdrant/Redis readiness and restore evidence in `PHASE5_6_ACCEPTANCE.md` |
| Observability | Partial | Bounded metrics and optional OTel exist; credentialed Prometheus scrape and worker trace export remain open |
| Performance | Baseline only | `PHASE7_PERFORMANCE_REPORT.md`; model, Qdrant, cache, PostgreSQL and load results remain unmeasured |
| Hosted providers | OpenRouter guarded/previously verified; Groq blocked | No paid fallback; account-specific entitlement/quota evidence is not present |
| Ollama GPU | Externally blocked | Existing CUDA shared-object initialization failure; CPU/local path remains available |

## Verification executed in this batch

- Focused persistence/vector/dataset suite: `15 passed in 5.57s`.
- Deterministic suite with lightweight overrides: `1128 passed, 17 deselected,
  2 warnings in 109.52s`; one catalog test still observes the repository
  `.env` hosted catalog state and is not counted as a clean acceptance pass.
- Retrieval baseline: 500 synthetic chunks and 200 repetitions. BM25 median
  1.801 ms / p95 3.706 ms; dense in-memory median 1.300 ms / p95 2.630 ms.
- `git diff --check`: passed.

## Security status

Trusted tenant identity is now propagated into dataset API calls, conversation
and dataset SQL repository methods, and Qdrant payload filtering/writes. Legacy
unowned rows are rejected when a protected tenant scope is supplied. This is
not yet a complete repository-wide proof: jobs, traces, artifacts, MLflow,
Redis cache identities, document repository calls and all worker producers
still require a real two-tenant integration matrix.

Python execution remains disabled because restricted in-process `exec` is not a
sandbox. No browser/search transport is enabled; URL validation alone is not a
browser security boundary. No credentials, private data, model weights,
backups or volumes were added to the change.

## Release instructions and blockers

Use the normal Phase 5/6 procedure in [PHASE5_6_ACCEPTANCE.md](./PHASE5_6_ACCEPTANCE.md):
start Docker Desktop, provide ignored `POSTGRES_PASSWORD` and a 32-character
`LLMOPS_AUTH_JWT_SECRET`, run the Phase 5/6 Compose file, upgrade Alembic to
head, and bootstrap identity once. Do not expose the deployment to untrusted
users until the open tenant matrix, credentialed metrics scrape and tool
isolation gates are closed.

The exact next implementation action is to run the synthetic two-tenant
PostgreSQL/Qdrant/Redis matrix against isolated named volumes and thread the
trusted tenant context through document, trace, artifact, cache and worker
publication paths.
