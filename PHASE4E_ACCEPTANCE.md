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

## Closure A — runner persistence and checkpoint recovery

Audit checkpoint: `0fb1ed2dcffdb2f72d371229530eb27cab342c46`.

| Runner family | Persistence path | Checkpoint policy | Evidence | Status |
|---|---|---|---|---|
| Deterministic/semantic/LLM evaluation | Operation registry -> `SqlOperationResultRepository` aggregate and case rows | Evaluation case identity; compatible reuse | Focused runner/API tests; PostgreSQL publication contract | Implemented; real restart coverage pending |
| Judge calibration | Shared operation result publication | Case identity includes judge/configuration | Focused calibration tests | Implemented; real restart coverage pending |
| RAG evaluation/benchmark | Shared operation result publication | Dataset/retrieval/generation/judge identity | Focused RAG runner tests | Implemented; real restart coverage pending |
| Standard/multi-model benchmark | Shared operation result publication | Dataset hash, provider/model, generation config and threshold | Isolated PostgreSQL worker verifier with forced termination | Verified |
| Prompt experiment | Shared operation result publication | Variant and case identity includes rendered prompt/config | Focused experiment tests | Implemented; real restart coverage pending |
| Regression | Shared operation result publication | Case/model/config/expected-output identity | Focused regression tests | Implemented; real restart coverage pending |
| Static red team | Shared operation result publication | Attack/model/judge/defense configuration identity | Focused red-team tests | Implemented; real restart coverage pending |
| Adaptive red team | Shared operation result publication | No unsafe mid-loop replay; stateful loop remains non-checkpointed | Explicit registry policy | Provider/state dependent limitation |
| Agent trajectory evaluation | Shared result/trajectory repositories where applicable | Safe case boundaries only; side-effect replay not automatic | Repository and deterministic agent tests | Implemented with recovery limitation |

### Closure A infrastructure evidence

- Alembic `0007_phase4e_case_results` upgraded an isolated PostgreSQL database
  from `0003_phase4d_durable_jobs` through head, preserving synthetic Phase 4D
  job/attempt rows and verifying foreign keys, indexes and transactions.
- An independent Windows worker process claimed a synthetic benchmark, was
  forcibly terminated immediately after the first checkpoint (`exit=42`), the
  expired lease was recovered, and a second worker completed the job. The
  final database contained two checkpoints, two case rows and one aggregate;
  the recovery process inferred only the remaining case.
- Deterministic suite: `1109 passed, 17 deselected, 2 warnings in 111.58s`.
  Focused runner/API suite: `94 passed, 2 warnings in 19.58s`; result and
  operation repository tests: `4 passed, 2 warnings in 19.90s`.

Closure A is accepted for the bounded runner persistence/checkpoint scope with
the limitations above. It does not accept the broader Phase 4E dashboard,
historical-import, hosted-entitlement, streaming-interruption or Phase 5
security requirements.

## Hosted provider live verification — 2026-12-25

| Provider | Authentication | Account-level free evidence | Live inference | Status |
|---|---|---|---|---|
| Groq | Official `/openai/v1/models` returned HTTP 200 and 11 current models | Not available from the API; exact organization limits require Groq Console Limits page | Not attempted | Blocked, fail-closed |
| OpenRouter | `/api/v1/key` and `/api/v1/models` authenticated successfully | `is_free_tier=true`, free counter 0 used / 50 limit / 50 remaining; selected `:free` models report zero prompt/completion pricing | ModelGateway, FastAPI chat and native stream verified with current free models | Verified for free-tier scope |

Current OpenRouter free catalog evidence included 458 total models, 14
`:free` variants and 18 zero-priced models. The application enables only the
explicit `openrouter/free` route after the local ignored flag is verified;
catalog price metadata alone does not enable arbitrary models or fallback.

## Closure B - provider answer contract and historical source coverage

- Native streaming preserves provider finish reason, usage including
  reasoning-token counts, requested model and resolved/actual model metadata.
- Provider completion is separate from user-answer success. Chat and RAG
  streaming publish an `empty_user_answer` error and do not persist an empty
  assistant message when reasoning-only output exhausts its token budget.
- `scripts/migrate_file_storage.py` validated 17/17 current data sources with
  no conflicts. Typed Chat, RAG Chat and dataset records have import paths;
  legacy evaluation, judge calibration, benchmark, run, regression, red-team,
  agent-trajectory and document sources are preserved as controlled artifact
  references where no lossless typed importer exists. No source is deleted.
- Focused Closure B verification: `25 passed, 2 warnings` after the final
  reasoning-only adapter fix; compileall passed. Final deterministic suite:
  `1117 passed, 17 deselected, 2 warnings in 106.49s` with hosted credentials
  and durable backends disabled.
- Three small authorized OpenRouter requests were used. The final native
  stream preserved `finish_reason=length`, `completion_tokens=16`,
  `reasoning_tokens=16`, and an actual free-model identity for requested
  `openrouter/free` while producing no visible text. The final non-streaming
  request also preserved provider completion with `text_present=False`. No
  paid or Groq request was made; the first request exposed the null-content
  adapter gap that was fixed and covered deterministically before the final
  two requests.

The full deterministic suite and final live OpenRouter streaming acceptance
remain the closure gates. Groq remains disabled and Ollama GPU remains
externally blocked.

## Closures C-F implementation checkpoint - 2026-12-26

Closure C adds durable agent step snapshots through the existing PostgreSQL
job/checkpoint backend. Restored runs retain execution and trace IDs, completed
tool steps are not replayed, tool calls have stable identities, checkpoint
publication is owner-fenced, and cancellation/empty final output remain failure
outcomes. Trajectories can be listed and retrieved from PostgreSQL after process
memory is gone. Ambiguous side effects are not automatically replayed.

Closure D adds shared API-mode dashboard clients for models, routing, runs,
jobs, agent history, trajectories and cancellation. Chat and RAG honor the same
explicit API-mode selection. See [PHASE4E_DASHBOARD_ACCEPTANCE.md](./PHASE4E_DASHBOARD_ACCEPTANCE.md).

Closure E adds row-locking for PostgreSQL conversation saves, artifact metadata
inspection/reconciliation, safe filesystem-first artifact deletion, and keeps
scoped vector repair, Redis owner-safe leases and fail-closed coordination
semantics explicit.

Final deterministic evidence: `1121 passed, 17 deselected, 2 warnings in
109.69s`; compilation and `git diff --check` passed. Full infrastructure status
reported PostgreSQL authentication, Alembic `0007_phase4e_case_results`, Qdrant,
Redis, API readiness, independent worker readiness and Streamlit availability.
No additional hosted requests were made in this batch. Phase 4E remains
conditionally accepted with the documented browser, Groq entitlement, Ollama
GPU, and cross-store atomicity limitations; Phase 5 was not started.

The isolated PostgreSQL agent verifier
`scripts/verify_phase4e_agent_worker.py` passed with
`agent_checkpoint=verified restart_recovery=verified no_duplicate_tool_step=verified trajectory=verified`.
