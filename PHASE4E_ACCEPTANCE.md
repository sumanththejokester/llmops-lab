# Phase 4E Acceptance Audit

Audit baseline: `61f43efb7befa86c7782f719b973ed17d2db978c`, 2026-12-25.
The matrix is evidence-based; mocked tests are not represented as real-provider
verification.

| Milestones | Final classification | Evidence |
|---|---|---|
| 1–6 discovery, catalog, routing, failures | Implemented locally; hosted provider entitlement blocked | `app/models/discovery.py`, `catalog.py`, `errors.py`; deterministic discovery/failure tests; read-only Ollama `/api/tags` returned 3 installed models; Groq/OpenRouter remain disabled without authorized entitlement evidence |
| 7–9 persistence and migrations | Implemented and PostgreSQL migration verified | Alembic `0004`–`0006`; isolated PostgreSQL upgrade to `0006_phase4e_operation_results`; synthetic job/attempt/trace rows reopened and read; FK/index/transaction checks passed |
| 10–11 traces and lifecycle | Implemented for synchronous gateway, worker result envelopes and SQL run logging; streaming provider interruption remains limited | `run_logger.py`, `trace_repository.py`, `worker.py`; deterministic trace tests and isolated PostgreSQL trace persistence |
| 12 artifact storage | Implemented local controlled store | `app/persistence/artifacts.py`; hash, size, content type, relative path and atomic publication tests |
| 13 MLflow consistency | Contract documented; PostgreSQL is application authority, MLflow projection | `app/tracking/*`, `ARCHITECTURE.md`; no cross-system atomicity claim |
| 14 historical migration | Dataset importer implemented; generalized Chat/RAG/run imports remain incomplete | `scripts/migrate_file_storage.py`; dry-run/conflict behavior verified for supported dataset format |
| 16 checkpoints | Benchmark per-case reuse integrated; other stateful runners remain partial | `SqlCaseCheckpointRepository`, `BenchmarkRunner`, worker integration; compatible identity tests; no arbitrary mid-inference continuation |
| 17 durable agents | Implemented persistence path; step-level side-effect replay remains restricted | `SqlAgentTrajectoryRepository`, durable agent worker path; deterministic trajectory tests; Python disabled and Browser unavailable by policy |
| 18 cancellation | Queued/retry/cooperative batch cancellation implemented; provider interruption is provider-dependent | durable job manager tests and worker callbacks; client disconnect never claims provider termination |
| 19–21 reconciliation/cache | Implemented and real isolated Qdrant/Redis verified | scoped `VectorReconciler.repair`; dedicated Qdrant collection passed missing/orphan/idempotent repair; Redis namespace passed cache invalidation, rate, permit and cooldown checks |
| 22 multi-worker consistency | Durable job ownership/idempotency verified; all domain publication races not fully closed | PostgreSQL uniqueness/fencing tests and real synthetic worker job events; artifact/index-generation concurrency remains limited |
| 24–25 dashboard architecture | Agents API mode and runtime-derived capabilities implemented; complete page matrix not verified | `app/dashboard/main.py`, `api_client.py`; API failure has no silent embedded fallback |
| 26–35 feature workspaces | Existing routes preserved; full API-backed integration remains partial | operation registry covers evaluation, benchmark, RAG, calibration, experiment, regression, red-team and agent operations; page-by-page browser/AppTest evidence is incomplete |
| 36 dashboard verification | Partially verified | deterministic API/data tests; no complete browser run |
| 37–41 acceptance/docs/debt | Audit and documentation updated; full Phase 4E acceptance not claimed | this report, `STATE.md`, `TECHNICAL_DEBT.md`, and regression evidence |

## Actual infrastructure evidence

- PostgreSQL: fresh isolated databases upgraded from empty through `0006`; the
  first real run exposed the 32-character Alembic version-column defect, fixed
  by widening that column on PostgreSQL before revision `0005` records itself.
- Qdrant: collection `phase4e_68d981f1fad6` passed scoped missing-vector repair,
  scoped orphan removal and final consistency check using synthetic records.
- Redis: namespace `phase4e-543510c9848346ce83ddda4e143461bb` passed health,
  invalidation, cache stampede helper, atomic rate limiting, leased permit and
  provider cooldown checks.
- Durable worker: an isolated PostgreSQL synthetic job reached `succeeded` with
  `submitted`, `claimed`, `started`, three `progress`, `completed` and terminal
  events; the worker row transitioned to `stopped`. The Windows process handle
  can outlive the durable worker row briefly, so process-exit latency is not
  claimed as stronger than the database evidence.
- Ollama: read-only discovery used `/api/tags` and did not generate or download.

## Explicit limitations

Hosted Groq/OpenRouter entitlement, free quota and account access were not
authorized for live verification. No hosted inference or billing action was
performed. GPU inference remains externally blocked. Full historical Chat/RAG
importers, all runner-specific checkpoints, streaming trace persistence,
complete dashboard browser regression, and exactly-once cross-store publication
remain Phase 4E technical debt and must not be closed by documentation alone.

Phase 5 was not started.
