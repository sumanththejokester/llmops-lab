# LLMOps Lab Technical Debt Register

Permanent register of incomplete, deferred, blocked, restricted and unverified
capabilities. This register is evidence-driven: documentation, mocks or a
passing unit test do not close an issue by themselves. Each issue must retain
the required acceptance and verification evidence when resolved.

## Phase 5/6 continuation additions (2026-12-26)

| ID | Description | Current behavior | Expected behavior | Root cause | Priority | Target phase | Dependencies | Acceptance criteria | Required verification | Status | Closure evidence / commit |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P56-CI-001 | Hosted rerun after dependency/Compose fixes | CI must install reproducibly, run deterministic tests/security checks and validate Compose interpolation. | Both hosted deterministic and compose-config jobs pass. | None after pushed remediation. | P0 | Phase 5/6 | GitHub Actions runner | New run has both jobs green without weakened checks. | `gh run watch` and `gh run view --log-failed`. | RESOLVED | Run `51986292513` passed on commit `ad4b194`; deterministic 2m56s, Compose 8s. Pip-audit has only the documented CVE-specific Pillow exception; CPU torch is separately queried through OSV. |
| P56-OBS-001 | Prometheus scrape authentication | API metrics are authenticated and return bounded values with a tenant token; existing Prometheus target has no credential injection. | Prometheus scrapes the authenticated API and Grafana displays live values. | Static observability Compose lacks a safe runtime credential file. | P1 | Phase 5/6 | Secret injection and scrape-network policy | Target is up and query returns actual `llmops_api_requests_total`. | Start observability profile, inspect targets/query, verify redaction. | OPEN | â€” |
| P56-TOOLS-001 | Isolated Python execution backend | Python tool remains disabled; no Docker socket or approved sandbox runtime is exposed to the application. | Non-root, no-network, bounded isolated execution is enabled only with a credible backend. | Safe runtime isolation is not available inside the application deployment. | P1 | Phase 5/6 | Sandbox runtime authority | Benign execution and negative isolation tests pass. | Container/seccomp/resource/cleanup integration tests. | BLOCKED | Precise blocker verified: app containers have no safe execution backend; unsafe in-process exec remains disabled. |
| P56-TENANT-001 | Repository-wide tenant propagation | Chat, dataset and Qdrant boundaries now have trusted tenant-scoped methods; several producer paths still carry tenant identity in metadata or job payloads and are not uniformly threaded to every repository. | Every protected read/write is tenant-scoped at API, service, repository and worker boundaries; ambiguous legacy records fail closed. | Phase 5 ownership was added incrementally across heterogeneous file, SQL and derived stores. | P0 | Phase 5/6 | Tenant context in every producer and derived-store operation. | Two-tenant PostgreSQL/Qdrant/Redis integration matrix, pagination/list/guessed-ID negatives, and worker publication checks. | IN_PROGRESS | Repository negative tests pass and Qdrant trusted scope was added; complete real multi-service matrix remains open. |
| PERF-009 | Reproducible retrieval baseline | A synthetic in-memory retrieval benchmark now records environment, workload, monotonic timings and percentiles. | Phase 7 report covers applicable retrieval methods and separates unmeasured infrastructure/model paths. | Qdrant, reranker and load measurements require running services and bounded additional workload design. | P1 | Phase 7 | Stable benchmark commands and no fabricated values. | Rerun script and preserve raw output/report. | IN_PROGRESS | `PHASE7_PERFORMANCE_REPORT.md`; BM25 and dense measurements executed 2026-12-26. |

### 2026-12-26 evidence overrides

- `DEP-001` is **RESOLVED**: API, worker, Streamlit, PostgreSQL, Qdrant and
  Redis images built and the isolated Compose project reached health/readiness;
  Alembic reported `0009`.
- `DEP-002` is **RESOLVED**: hosted run `51986292513` passed all deterministic
  and Compose jobs; no image publishing or public deployment occurred.
- `DEP-003` remains **IN_PROGRESS**: isolated PostgreSQL backup/restore passed,
  but scheduled retention/encryption and wall-clock duration evidence remain.
- `DEP-004` remains **IN_PROGRESS**: isolated Qdrant snapshot recovery passed;
  application document/index reconciliation remains unverified.
- `DEP-005` remains **IN_PROGRESS**: PostgreSQL/Qdrant restore and Redis
  restart recovery passed with synthetic data; RPO/RTO durations were not
  instrumented.
- `DEP-006` remains **IN_PROGRESS**: the runbook and technical drill exist;
  broader application post-restore checks remain open.
- `DEP-007` is **RESOLVED**: hosted pip-audit passed with only the documented
  CVE-specific Pillow exception, and CPU-only torch is separately checked via
  OSV with an explicitly unverified result classification.

## Status and priority conventions

- `OPEN`: work is known and not yet complete.
- `IN_PROGRESS`: implementation has started but acceptance is incomplete.
- `BLOCKED`: external authority, infrastructure or a reproduced blocker prevents closure.
- `DEFERRED`: intentionally assigned to a later phase with a reason.
- `RESOLVED`: implementation and required verification are complete; closure evidence and commit are recorded.
- `NOT_APPLICABLE`: evidence proves the issue does not apply; the rationale is recorded.
- Priority: `P0` prevents trustworthy release, `P1` is important for the target phase, `P2` is planned improvement, `P3` is optional or optimization work.

Closure format for unresolved issues is `—`. A future phase must review all
issues targeted to it before implementation begins and update this file before
the phase is accepted.

## Dashboard and model integration — target Phase 4E

| ID | Description | Current behavior | Expected behavior | Root cause | Priority | Dependencies | Acceptance criteria | Required verification | Status | Closure evidence / commit |
|---|---|---|---|---|---|---|---|---|---|---|
| DASH-001 | Interactive agent execution from Agents page | Page reads a historical JSON evaluation and does not submit an agent run. | Page accepts an input, runs the configured agent and displays the result. | Dashboard page has no runtime/API submission flow. | P1 | Agent API, durable or process-local run UX | Successful and failed runs can be submitted from the page with no hidden inference. | Streamlit functional test plus mocked API and one authorized local smoke. | DEFERRED | — |
| DASH-002 | Live tool-call visualization | Tool calls are visible only in a stored evaluation snapshot. | Agent steps, tool name, arguments, output and errors update during execution. | No event stream or live agent state contract in the dashboard. | P1 | DASH-001, durable agent events | Tool-call timeline renders for success, failure and cancellation. | API/UI regression tests and browser verification. | DEFERRED | — |
| DASH-003 | Agent trajectory inspection | No interactive trajectory viewer; summary fields are static. | Users can inspect ordered steps, model output, tool calls, observations and errors. | Trajectory data is not exposed as a durable query resource for the page. | P1 | DASH-002, PERSIST-009 | Complete trajectory view retains correlation IDs. | Synthetic trajectory persistence and UI tests. | DEFERRED | — |
| DASH-004 | Runtime tool registry display | Capabilities are hard-coded in the page. | Page reports the actual registered tools and safety state. | UI is not connected to `ToolRegistry`. | P1 | DASH-001, SEC-008 | Display matches runtime registry and policy. | Registry/API contract tests and browser check. | IN_PROGRESS | Agents page now derives tools from runtime/API; full browser matrix remains. |
| DASH-005 | Accurate tool capability indicators | Python and Browser are shown as implemented although Python is disabled by default and Browser is not registered. | Indicators distinguish implemented, enabled, disabled, unavailable and unsafe. | Static capability list diverged from `build_agent_runtime`. | P1 | DASH-004, SEC-004/005 | No capability is labeled enabled unless executable in the selected runtime. | Compare rendered indicators with factory registry and policy tests. | IN_PROGRESS | Runtime-derived indicators implemented and deterministic API/dashboard tests pass; browser evidence remains. |
| DASH-006 | Dynamic Ollama model discovery | Catalog contains explicitly configured local models; it does not query `/api/tags`. | Installed Ollama models appear with availability and compatibility status. | Catalog is static by design and has no discovery cache. | P1 | Ollama health, catalog merge policy | Discovery failure preserves configured safe routes; installed models are not silently treated as benchmarked. | Mock `/api/tags`, unavailable-server and real read-only discovery tests. | RESOLVED | `app/models/discovery.py`, catalog refresh endpoint; mocked tests pass and real `/api/tags` returned 3 models on 2026-12-25. |
| DASH-007 | Consistent model catalog across dashboard pages | Chat, RAG, routing and API paths can derive model lists independently. | All pages use one provider/model catalog and the same enablement semantics. | Multiple dashboard/runtime construction paths. | P1 | DASH-006, API catalog | Same `(provider, model)` set and metadata appears across pages. | Cross-page contract test and browser verification. | OPEN | — |
| DASH-008 | Groq/OpenRouter free eligibility verification | Routes require a key and explicit flag, but entitlement, quotas and current free model IDs remain unverified. | Only currently verified zero-cost routes are enabled with evidence. | Verification requires account/provider evidence not available locally. | P0 | Owner/provider account authorization | Evidence records model IDs, free entitlement, quotas and date; no paid fallback. | Guarded authorized smoke only after explicit verification. | BLOCKED | — |
| DASH-009 | Clear model/routing enablement reasons | Catalog has flags but UI does not explain every disabled route. | UI explains missing key, unverified eligibility, unavailable service or policy rejection. | Reason codes are not part of the dashboard model contract. | P1 | DASH-006, DASH-008 | Every route has a safe human-readable reason and machine-readable code. | Catalog/API tests for each gate and UI rendering test. | IN_PROGRESS | Missing-key/free-verification reasons are now catalog metadata; UI-wide rendering remains. |
| DASH-010 | Routing policy administration | Routing page is read-only and uses hard-coded demonstration constraints. | Authorized users can inspect and safely edit policy with validation and audit. | No policy persistence or administration API. | P2 | Authentication/RBAC, persistent settings | Policy changes are validated, persisted, auditable and reversible. | API, persistence, authorization and browser tests. | DEFERRED | — |
| DASH-011 | Complete API-backed dashboard integration | Chat and RAG have API adapters; other pages remain file/process-local or static. | Supported dashboard pages use API contracts consistently. | API resources and UI adapters were delivered incrementally. | P1 | DASH-001/003, PERSIST-001..009 | API mode works for every supported page without silent embedded fallback. | Matrix test with API mode and unavailable API failure checks. | OPEN | — |
| DASH-012 | Streamlit deprecation corrections | `use_container_width` deprecation warnings remain. | Current Streamlit width API is used throughout. | Existing UI calls were not fully migrated. | P2 | Streamlit version policy | No project-generated deprecation warnings on supported pages. | Run dashboard smoke with warnings captured. | OPEN | — |
| DASH-013 | Comprehensive dashboard regression tests | Some pages have data tests; full page interactions remain manually verified or unverified. | Every page has deterministic loading, error and key-flow coverage. | Streamlit UI is not covered by a complete test harness. | P1 | DASH-001..012 | CI-safe tests cover all pages, modes, disabled routes and failure states. | Focused suite plus browser smoke on each page. | OPEN | — |

## Persistence and consistency — target Phase 4D/4E

| ID | Description | Current behavior | Expected behavior | Root cause | Priority | Dependencies | Acceptance criteria | Required verification | Status | Closure evidence / commit |
|---|---|---|---|---|---|---|---|---|---|---|
| PERSIST-001 | Persistent evaluation results | Existing evaluation runners/loggers remain file-backed or external. | Evaluation records and result metadata survive restart in PostgreSQL. | Phase 4A/4B persisted operational and RAG metadata only. | P1 | Schema, repositories, migration tooling | Results retain IDs, roles, datasets, hashes, metrics, failures and timestamps. | PostgreSQL restart integration and API tests. | DEFERRED | — |
| PERSIST-002 | Persistent judge calibration results | Calibration data is stored by existing file workflow. | Calibration cases, scores and errors are queryable durably. | No PostgreSQL repository/table. | P1 | PERSIST-001 | Independent judge/target identity and calibration evidence survive restart. | Synthetic persistence and rollback tests. | DEFERRED | — |
| PERSIST-003 | Persistent benchmark results | Benchmark artifacts use existing loggers/tracking. | Benchmark metadata and measured results are durable and queryable. | No normalized benchmark repository. | P1 | PERSIST-001, artifact abstraction | Dataset/model/provider roles and measured evidence are retained. | PostgreSQL integration and API pagination tests. | DEFERRED | — |
| PERSIST-004 | Persistent experiment metadata | Prompt experiments remain file/MLflow-oriented. | Experiment definitions, variants, metrics and references persist. | Existing MLflow adapter is not the application query store. | P1 | Artifact abstraction, PERSIST-003 | Experiment identity and artifact references survive restart. | Migration/repository and API tests. | DEFERRED | — |
| PERSIST-005 | Persistent regression results | Regression reports remain existing file-backed records. | Baselines, comparisons, thresholds and outcomes are durable. | No relational regression repository. | P1 | PERSIST-001, PERSIST-004 | Results remain reproducible and conflict-safe. | Synthetic regression persistence and restart test. | DEFERRED | — |
| PERSIST-006 | Persistent red-team results | Red-team reports remain file-backed. | Attack, defense, judge and failure outcomes persist with safe metadata. | No durable red-team result schema/repository. | P1 | Security policy, PERSIST-001 | Status denominators and provider/model roles survive restart. | Synthetic reports and API tests; no external targets. | DEFERRED | — |
| PERSIST-007 | Persistent agent trajectories | Agent trajectories are in-memory or historical JSON snapshots. | Steps, tool calls, observations, errors and correlation IDs persist. | No durable agent trajectory repository. | P1 | DUR-008, PERSIST-009 | Restart does not lose completed trajectory evidence. | PostgreSQL integration with synthetic tools. | IN_PROGRESS | `SqlAgentTrajectoryRepository` and `agent_executions/agent_steps` schema plus SQLite contract tests; real worker restart evidence remains. |
| PERSIST-008 | Persistent trace spans/events | Run metadata is persisted, but spans/events remain incomplete/non-durable. | Trace hierarchy and events are queryable with redaction policy. | Phase 4A deliberately scoped operational run rows. | P1 | PERSIST-009, SEC-007 | Span/event correlation, timing and sensitive-content policy are verified. | API/repository, rollback and redaction tests. | IN_PROGRESS | Trace rows/repository and PostgreSQL-backed operational view implemented; isolated migration and restart verification remain. |
| PERSIST-009 | Historical Chat/RAG migration | Explicit dataset import exists; historical Chat/RAG JSONL migration is not complete. | Supported historical records import idempotently without source deletion. | Formats and conflict semantics need dedicated importers. | P1 | Schema adapters, migration fixtures | Dry-run counts, duplicate/conflict reports and preserved IDs/timestamps. | Synthetic fixtures and isolated PostgreSQL imports. | OPEN | — |
| PERSIST-010 | PostgreSQL/Qdrant consistency recovery | Reconciliation is read-only and reports missing/orphan vectors. | Controlled repair can safely reindex or remove derived records. | No repair command or durable repair queue. | P1 | Durable jobs, idempotent indexer, audit log | Repair is explicit, bounded, auditable and resumable. | Fault-injection integration tests and restart verification. | IN_PROGRESS | Scoped dry-run/confirmed repair, bounded deletion, missing-vector rebuild and cache invalidation implemented; real Qdrant repair/restart evidence remains. |
| PERSIST-011 | Artifact storage abstraction | Large files/artifacts remain local or MLflow-specific. | Services use a controlled artifact interface with durable references. | Artifact handling grew independently in subsystems. | P1 | Deployment/storage policy | Paths/URIs, checksums, retention and access policy are consistent. | Local backend tests and migration/reference verification. | IN_PROGRESS | `LocalArtifactStore` and `artifacts` metadata schema with hash/size/type/path controls; domain adoption and migration remain. |
| PERSIST-012 | Remaining multi-worker consistency gaps | Database repositories exist, but jobs, idempotency, locks and vector writes are not fully multi-worker safe. | Concurrent workers have explicit consistency guarantees. | Process-local state and two-store writes remain. | P0 | Distributed coordination, durable execution | Lost-update, duplicate and failover behavior is specified and tested. | Multi-process integration/load tests. | OPEN | — |

## Distributed coordination — target Phase 4C

| ID | Description | Current behavior | Expected behavior | Root cause | Priority | Dependencies | Acceptance criteria | Required verification | Status | Closure evidence / commit |
|---|---|---|---|---|---|---|---|---|---|---|
| DIST-001 | Shared rate limits | Local mode remains process-local; Redis mode shares provider windows through atomic sorted-set scripts. | All Redis-mode workers share provider quota state. | Phase 4C added the Redis coordinator. | P1 | Redis, provider policy | Atomic bounded windows preserve free-only policy and fail closed on Redis outage. | Redis multi-client and failure tests. | RESOLVED | Phase 4C integration: `tests/test_coordination.py::test_redis_rate_limit_and_cooldown_are_shared`; commit `68fa3ca` |
| DIST-002 | Shared inference concurrency | Local mode remains process-local; Redis mode uses leased atomic permits for gateway inference. | Redis-mode concurrency caps apply across workers. | Phase 4C added owner-scoped Redis permits. | P1 | Redis or worker coordinator | Global cap, timeout and safe release are observable. | Spawned multi-process saturation test. | RESOLVED | Phase 4C integration: `test_redis_permit_is_shared_across_independent_processes`; commit `68fa3ca` |
| DIST-003 | Shared provider cooldown | Redis mode stores provider cooldown TTL/state shared by clients; local mode remains local. | Provider failures coordinate retry cooldown across workers. | Phase 4C added shared cooldown keys. | P1 | DIST-001 | Shared cooldown bounds retry storms without fabricating provider success. | Independent Redis client cooldown test. | RESOLVED | Phase 4C integration: `test_redis_rate_limit_and_cooldown_are_shared`; commit `68fa3ca` |
| DIST-004 | Embedding caching | Compatible embedding requests can use a versioned Redis cache; local mode can use the same abstraction in memory. | Compatible embeddings are reused across processes without cross-model collisions. | Phase 4C added `CachingEmbeddingProvider`. | P2 | Redis, embedding identity | Key includes content/model/version/dimension and TTL is bounded. | Embedding cache hit/miss compatibility tests. | RESOLVED | Deterministic `test_embedding_cache_uses_model_version_and_content`; commit `68fa3ca` |
| DIST-005 | Retrieval caching | Prepared RAG retrieval results can use a bounded, namespaced Redis cache. | Repeated retrieval reuses only matching document/config/query results. | Phase 4C added `CacheCoordinator` integration to `RAGService`. | P2 | Redis, query normalization | Cache respects document/version/filter identity and TTL. | Retrieval scope and cache tests. | RESOLVED | Deterministic `test_retrieval_cache_is_document_scoped_and_invalidated`; commit `68fa3ca` |
| DIST-006 | Cache invalidation | Document replacement/deletion invalidates dependent retrieval keys before/with index mutation; controlled scoped repair now invalidates after successful changes. | No stale retrieval after a completed replacement/deletion. | PostgreSQL and Qdrant are separate stores; no atomic cross-store transaction. | P1 | DIST-004/005, PERSIST-010 | Replacement/deletion invalidates all document-scoped cache entries and reconciliation can detect store drift. | Invalidation tests plus Qdrant/PG repair verification. | IN_PROGRESS | Scoped repair/cache invalidation implementation and deterministic tests pass; real Qdrant repair and concurrent integration remain. |
| DIST-007 | Cache stampede protection | Redis mode uses owner-token locks with bounded wait; local mode uses process-local locks. | Concurrent misses have one origin computation while a lease is valid. | Phase 4C added owner-safe lock scripts and `CacheCoordinator`. | P2 | Redis, durable execution | Concurrent miss has bounded origin calls; expired locks are recoverable. | Real Redis stampede/lease-expiry test. | RESOLVED | Phase 4C integration: `test_redis_lease_expiry_cache_stampede_and_invalidation`; commit `68fa3ca` |
| DIST-008 | Redis failure handling | Redis mode fails closed for rate limits, permits and cooldowns; cache behavior is explicit compute-through; readiness reports Redis health. | Redis outage has safe documented degradation and no silent coordination bypass. | Phase 4C added typed outage handling and readiness integration. | P1 | Redis deployment policy | No unsafe fallback; recovery works after Redis returns. | Failure injection and API readiness checks. | RESOLVED | Phase 4C Redis failure test and live `/health/ready` verification; commit `68fa3ca` |

## Durable execution — target Phase 4D

| ID | Description | Current behavior | Expected behavior | Root cause | Priority | Dependencies | Acceptance criteria | Required verification | Status | Closure evidence / commit |
|---|---|---|---|---|---|---|---|---|---|---|
| DUR-001 | Persistent jobs | Local jobs remain process-local; PostgreSQL mode persists job state and transitions. | Job records and transitions survive restart. | Phase 4D added durable job tables and manager. | P0 | PostgreSQL schema, workers | State machine is durable and transition-safe. | PostgreSQL restart integration and state tests. | RESOLVED | `tests/test_durable_jobs.py::test_postgres_durable_claim_and_restart_persistence`; commit `285149c` |
| DUR-002 | Independent workers | `python -m app.worker` independently claims and executes allowlisted jobs. | Workers execute jobs independently from API processes. | Phase 4D added worker entry point and operation registry. | P0 | DUR-001, distributed coordination | Worker health, ownership and backpressure are explicit. | Isolated worker process integration. | RESOLVED | `test_independent_worker_process_executes_synthetic_job_and_recovers_termination`; commit `285149c` |
| DUR-003 | Durable idempotency | PostgreSQL mode stores scoped fingerprints and job references transactionally; local mode remains process-local. | Equivalent retries reuse durable result; conflicts reject. | Phase 4D added `job_idempotency` with unique constraints. | P0 | DUR-001, PostgreSQL | Restart and concurrent duplicates are safe at the database boundary. | Conflict/retry/restart tests and independent API-process race. | RESOLVED | `test_postgres_independent_processes_share_idempotency_key` plus deterministic conflict/API tests; commit `285149c` |
| DUR-004 | Job retries | Retry-waiting state, bounded exponential jitter, attempts and classifications are persisted. | Retryable failures retry with bounded backoff and classification. | Phase 4D added attempt model and retry policy. | P1 | DUR-001/002 | Attempts, reasons and terminal state are recorded. | Durable retry state-machine and fault-injection tests. | RESOLVED | `test_retry_waiting_is_persistent_and_bounded`; commit `285149c` |
| DUR-005 | Worker leases | Claims have expiry, heartbeat/renewal and owner-token/generation fencing. | Work ownership expires and can be recovered safely. | Phase 4D added lease fields and conditional updates. | P0 | DUR-001/002, clock policy | Stale owners cannot overwrite newer state. | Lease expiry and stale-owner tests. | RESOLVED | `test_stale_owner_cannot_complete_newer_generation` plus real worker recovery; commit `285149c` |
| DUR-006 | Job recovery after restart | Expired running jobs become retry-waiting or recovery-required according to attempts. | Recoverable jobs resume or become terminal with evidence. | Phase 4D added recovery scan and worker crash policy. | P0 | DUR-001/005 | Restart recovery is deterministic and audited. | Actually terminated worker integration. | RESOLVED | Forced worker termination recovery passed in `test_independent_worker_process_executes_synthetic_job_and_recovers_termination`; commit `285149c` |
| DUR-007 | Cooperative cancellation | Durable cancellation is immediate for queued/retry-waiting jobs; running operations observe cooperative callbacks where implemented. | Cancellation propagates cooperatively and reports actual outcome. | Provider calls lack a universal interruption contract. | P1 | DUR-002, provider contracts | No false success/cancel claims. | Queued cancellation and long-running worker cancellation tests; provider interruption remains unverified. | IN_PROGRESS | Queued cancellation and cancellation state tests pass; active provider termination remains intentionally unclaimed |
| DUR-008 | Durable agent execution | Agent jobs can be submitted through the durable registry, but trajectory/step records remain existing result structures. | Agent execution, steps and recovery are durable. | Full trajectory repository and side-effect checkpointing are Phase 4E scope. | P1 | DUR-001..007, PERSIST-007 | Agent restart recovery preserves tool safety and correlation. | Synthetic durable agent integration and trajectory persistence. | IN_PROGRESS | Agent trajectory repository and step persistence added; provider/side-effect recovery is intentionally not claimed. |
| DUR-009 | Execution failure classification | Durable manager records retryable, invalid, policy, application, worker-crash and cancellation classes; provider/tool taxonomy is incomplete. | Retryable, permanent, cancelled, provider, tool and policy failures are distinct. | Worker mapping still needs a complete shared exception taxonomy. | P1 | DUR-004/007 | Classification drives retry and reporting consistently. | Matrix tests across jobs/providers/tools. | IN_PROGRESS | Shared provider/tool taxonomy and retry flags added with deterministic tests; worker-wide mapping remains partial. |

## Phase 4E closure audit — 2026-12-25

The following issues received implementation evidence in this checkpoint but
remain `IN_PROGRESS` unless the row above explicitly says otherwise:

- `DASH-004/005/009`: runtime-derived agent capability display and catalog
  disable reasons are implemented; full browser/page regression is pending.
- `DASH-006`: resolved by cached read-only discovery, refresh API, unavailable
  endpoint handling and real `/api/tags` evidence; this does not verify hosted
  provider entitlement (`DASH-008`, still `BLOCKED`).
- `PERSIST-007/008/010/011`: repositories, migrations, redaction, controlled
  repair and local artifact controls are implemented and unit-tested. An
  isolated PostgreSQL migration/trace/job verification and real isolated
  Qdrant repair run now provide infrastructure evidence; domain-wide runner
  adoption, restart retrieval and artifact adoption remain incomplete.
- `DUR-008/009`: durable trajectory persistence and shared taxonomy are
  implemented; side-effect replay, worker-wide mapping and restart acceptance
  remain incomplete.
- `DIST-006`: cache invalidation is wired to scoped repair and deterministic
  tests pass; isolated Qdrant and Redis invalidation checks pass. Concurrent
  replacement/index-generation verification and atomic cross-store publication
  remain open.
- Benchmark checkpoint integration is now present in the durable worker
  operation path with identity fingerprints and idempotent case reuse. Other
  batch runners still require the same integration; no new debt ID is
  registered until that broader requirement is audited.

External blockers: `DASH-008` and `FINAL-003` require owner-authorized
provider account evidence; `PERF-008` remains blocked by the reproduced GPU
runtime failure. No hosted inference, billing action or driver change was
performed. Phase 5/6/7/8 issues remain deferred under their registered scope.

Implementation evidence commits: `a62138e`, `61f43ef`; this working checkpoint
also contains the PostgreSQL migration compatibility correction, benchmark
checkpoint integration and real isolated infrastructure verification scripts.

## Security and observability — target Phase 5

## Local operations audit — 2026-12-25

| ID | Description | Current behavior | Expected behavior | Root cause | Priority | Dependencies | Acceptance criteria | Required verification | Status | Closure evidence / commit |
|---|---|---|---|---|---|---|---|---|---|---|
| OPS-001 | Shared local infrastructure configuration and startup | Application defaults used `llmops_dev`, while the existing PostgreSQL volume was initialized with the Compose-configured development credential; no shared full-profile startup automation existed. | FastAPI, workers, Streamlit and Alembic load one ignored local profile; startup is idempotent, health-gated and preserves volumes/processes outside scope. | Database fallback differed from Compose initialization and terminals had no consistent startup contract. | P1 | Docker Desktop, project virtual environment | Authentication succeeds; Alembic reaches head; PostgreSQL/Qdrant/Redis/Ollama/API/worker/Streamlit status is observable; safe stop preserves data. | Actual Windows PowerShell setup/start/status/stop run, synthetic durable job, migration verification and resource measurement. | RESOLVED | Existing container credential was verified without printing it; normal `llmops` DB upgraded from `0002_phase4b_vector_metadata` to `0007_phase4e_case_results`; scripts under `scripts/`; startup/readiness/synthetic job passed; final checkpoint is recorded in Git. |

### Hosted provider verification update — 2026-12-25

`DASH-008` remains `BLOCKED`, but its evidence is now provider-specific:
OpenRouter account-level free entitlement is verified for the current free
tier and a small live request succeeded; Groq authentication is verified but
account-specific free-plan limits are not exposed by the API. Groq still
requires owner verification in the Groq Console Limits page before any live
inference. No paid or unverified request was attempted.

OpenRouter live evidence includes current `/models` and `/key` responses,
`openrouter/free` catalog enablement, a successful ModelGateway/API request,
native streaming, Redis coordination and PostgreSQL run/trace persistence.
Free-model quota evidence was `0/50` used at verification time; it is
time-varying and must not be treated as a permanent allowance.

## Closure A runner persistence audit — 2026-12-25

Closure A implementation moved `PERSIST-001` through `PERSIST-006` from
unstarted work to active, evidence-backed implementation. Their table rows
remain intentionally non-resolved because the real PostgreSQL restart gate was
executed end-to-end for the benchmark family, while every other runner family
has deterministic integration coverage but not an independent real-provider
execution. The shared `SqlOperationResultRepository` and normalized
`operation_result_cases` table now provide the common publication contract.

`PERSIST-012` also has partial evidence: result and trajectory publication is
fenced by job ownership, result IDs are deterministic per job/operation, and
case rows are unique by logical result/case. The isolated forced-worker test
recovered a benchmark after the first checkpoint and verified that the already
completed case was not inferred again. This does not close all multi-worker
consistency requirements, especially cross-store publication and load testing.

`DUR-007`, `DUR-008`, and `DUR-009` remain `IN_PROGRESS`. Cancellation is
cooperative and partial results are preserved; provider interruption and safe
replay of side-effecting agent steps are not claimed. Agent trajectory
persistence is owner-fenced, but Closure A's forced termination evidence is
for the checkpointable benchmark operation, not arbitrary agent continuation.

| ID | Description | Current behavior | Expected behavior | Root cause | Priority | Dependencies | Acceptance criteria | Required verification | Status | Closure evidence / commit |
|---|---|---|---|---|---|---|---|---|---|---|
| SEC-001 | Authentication | API is intended for loopback and has no user authentication. | Requests require authenticated principals. | Security was explicitly out of Phase 4 scope. | P0 | Identity provider, deployment model | Unauthorized requests are rejected and identity is audited. | Security integration tests. | DEFERRED | — |
| SEC-002 | Authorization and RBAC | No role/permission system exists. | Actions and resources enforce least privilege. | No authorization policy/store. | P0 | SEC-001 | Role matrix is enforced on API, tools and admin flows. | Negative authorization tests. | DEFERRED | — |
| SEC-003 | Resource and tenant isolation | Single local workspace; no tenant boundary. | Data, vectors, artifacts and jobs are isolated by authorized tenant/resource. | Multi-tenancy is out of scope. | P0 | SEC-001/002, persistence keys | Cross-tenant access tests fail safely. | Isolation and query-filter tests. | DEFERRED | — |
| SEC-004 | Secure Python execution sandbox | Restricted builtins are trusted-local execution, not a sandbox. | Untrusted Python cannot escape enforced isolation. | In-process `exec` cannot provide a security boundary. | P0 | Isolation technology, authorization | Escape, resource and filesystem tests pass in isolated environment. | Adversarial sandbox suite. | DEFERRED | — |
| SEC-005 | Safe browser/search integration | Browser tool requires an injected provider and is not registered. | Browser/search has bounded, authorized, auditable access. | No provider, egress policy or browser sandbox. | P0 | SEC-001/002, network policy | No unauthorized external target access. | Mock and controlled target tests. | DEFERRED | — |
| SEC-006 | Distributed tracing | Traces are mainly generation/run-local. | End-to-end API, retrieval, tools and storage spans correlate. | No shared trace propagation/export pipeline. | P1 | PERSIST-008 | Trace completeness and redaction policy are verified. | Synthetic end-to-end trace assertions. | DEFERRED | — |
| SEC-007 | Centralized metrics | Metrics are local/dashboard-derived. | Operational metrics are centralized with retention and labels. | No metrics backend/export contract. | P1 | Deployment, tracing | Latency, errors, queues, retrieval and provider metrics are queryable. | Export and failure tests. | DEFERRED | — |
| SEC-008 | Security audit logging and tool permission enforcement | Tool allowlists exist, but UI/runtime capability reporting is inconsistent and audit logging is incomplete. | Every sensitive tool decision is authorized and auditable. | Safety policy and observability are separate. | P0 | SEC-001/002, DASH-004/005 | Allowed, blocked and failed tool calls have redacted audit records. | Negative tool tests and audit verification. | IN_PROGRESS | — |

## Deployment and reliability — target Phase 6

| ID | Description | Current behavior | Expected behavior | Root cause | Priority | Dependencies | Acceptance criteria | Required verification | Status | Closure evidence / commit |
|---|---|---|---|---|---|---|---|---|---|---|
| DEP-001 | Complete deployment configuration | Local Compose covers PostgreSQL and Qdrant only. | Reproducible application/API/worker deployment is documented and configured. | Production topology is out of scope. | P1 | Durable execution, security | Config, secrets, health, migrations and rollback are explicit. | Clean-environment deployment test. | DEFERRED | — |
| DEP-002 | CI/CD | No complete CI/CD pipeline is established. | CI runs quality gates and CD is controlled and reproducible. | Project remains local-first. | P1 | DEP-001 | Tests, migrations, security checks and artifacts are automated. | CI run evidence. | DEFERRED | — |
| DEP-003 | Database backups | No automated PostgreSQL backup procedure. | Backups are scheduled, encrypted/configured and retained. | Backup operations were outside Phase 4. | P0 | Deployment/security | Backup completes and is monitored. | Restore test against isolated environment. | DEFERRED | — |
| DEP-004 | Qdrant backups | Named volume persistence exists; backup workflow is absent. | Qdrant collections can be backed up and restored. | No snapshot/restore procedure. | P0 | DEP-003, PERSIST-010 | Vector and metadata consistency after restore is verified. | Qdrant snapshot/restore integration. | DEFERRED | — |
| DEP-005 | Restore verification | Restart persistence was verified; disaster restore was not. | Restore drills prove usable application state. | No recovery runbook or automation. | P0 | DEP-003/004 | RPO/RTO evidence and post-restore checks exist. | Scheduled isolated restore drill. | DEFERRED | — |
| DEP-006 | Disaster recovery procedures | No documented failover/DR procedure. | Recovery roles, sequence and external blockers are documented and tested. | Local development scope. | P0 | DEP-003..005 | Runbook is reproducible by another operator. | Tabletop and technical drill. | DEFERRED | — |
| DEP-007 | Dependency and vulnerability checks | Dependency versions are pinned by ranges; no continuous vulnerability gate. | Dependencies are audited and policy exceptions tracked. | No security scanning workflow. | P1 | CI/CD | Scan results and remediation SLAs are recorded. | CI scanner execution. | DEFERRED | — |

## Performance — target Phase 7

| ID | Description | Current behavior | Expected behavior | Root cause | Priority | Dependencies | Acceptance criteria | Required verification | Status | Closure evidence / commit |
|---|---|---|---|---|---|---|---|---|---|---|
| PERF-001 | HNSW versus exact retrieval benchmark | Qdrant exposes comparison support; no corpus benchmark is claimed. | Recall/latency/memory trade-offs are measured on representative corpora. | No benchmark dataset and protocol. | P1 | Persistent retrieval, benchmark storage | Reproducible p50/p95/recall report exists. | Real Qdrant benchmark without hosted inference. | DEFERRED | — |
| PERF-002 | Persistent sparse retrieval evaluation | BM25 remains application-level/in-memory. | Persistent sparse retrieval is evaluated or explicitly rejected with evidence. | No sparse index design. | P2 | PERF-001, Qdrant capabilities | Lexical recall/latency comparison is documented. | Synthetic corpus benchmark. | DEFERRED | — |
| PERF-003 | Vector quantization evaluation | Full-precision vectors are used. | Memory/recall impact of quantization is measured before adoption. | No measured corpus or capacity requirement. | P2 | PERF-001 | Decision is evidence-backed and reversible. | Qdrant quantization benchmark. | DEFERRED | — |
| PERF-004 | Retrieval recall/latency trade-offs | Retrieval quality and latency are not comprehensively measured. | Retrieval methods have measured quality/latency envelopes. | Existing profiles are illustrative. | P1 | Evaluation datasets, PERF-001/002 | Reports separate retrieval from generation quality. | Labeled retrieval benchmark. | DEFERRED | — |
| PERF-005 | Load and concurrency testing | No expensive load test has been run. | Supported concurrency, saturation and failure limits are known. | Distributed execution is not implemented. | P1 | DUR-002, DIST-002 | Load results include resource usage and failure behavior. | Controlled local load test. | DEFERRED | — |
| PERF-006 | Model initialization optimization | Import/startup and local model initialization are slow. | Warm/cold startup is bounded and documented. | Heavy model-related imports and local runtime behavior. | P2 | Profiling, Ollama runtime | Startup and first-request budgets are measured. | CPU/GPU profiling and repeated runs. | OPEN | — |
| PERF-007 | Test-suite performance optimization | Deterministic suite includes slow unmarked local embedding/reranker tests. | Tests are classified, parallelized or cached without weakening coverage. | Real local model tests remain in default deterministic path. | P2 | Test policy, model fixtures | Suite duration and marker semantics are documented. | Duration report before/after. | OPEN | — |
| PERF-008 | Ollama GPU runtime investigation | GPU path reproduced CUDA shared-object initialization failure; CPU path works. | GPU runtime is either repaired or explicitly certified externally blocked. | Environment/driver/runtime issue outside application code. | P1 | Authorized hardware investigation | Reproducible diagnosis or documented external blocker. | Controlled GPU/CPU comparison, no driver changes without authorization. | BLOCKED | — |

## Final acceptance — target Phase 8

| ID | Description | Current behavior | Expected behavior | Root cause | Priority | Dependencies | Acceptance criteria | Required verification | Status | Closure evidence / commit |
|---|---|---|---|---|---|---|---|---|---|---|
| FINAL-001 | Complete end-to-end functional verification | Phase-specific deterministic and integration checks exist; full product workflow is not closed. | All supported workflows pass from UI/API through persistence and providers. | Work is delivered incrementally. | P0 | DASH, PERSIST, DUR, SEC | Reproducible end-to-end matrix is green. | Full authorized E2E run. | DEFERRED | — |
| FINAL-002 | Every dashboard page verified | Some pages were manually verified; comprehensive current regression is incomplete. | Every page has current functional and error-state evidence. | No complete browser regression suite. | P0 | DASH-013 | Chat, RAG, runs, evaluations, agents, routing and red team verified. | Browser/automation evidence. | DEFERRED | — |
| FINAL-003 | Every supported model/provider path verified | Local models are cataloged; hosted paths remain unverified by policy. | Every enabled path has authorized runtime evidence. | Provider entitlement and GPU blockers. | P0 | DASH-008, PERF-008 | Evidence includes provider/model, date, cost policy and result. | Authorized provider matrix. | BLOCKED | — |
| FINAL-004 | Every enabled agent tool verified | Calculator/filesystem are registered; Python is disabled by default and Browser unavailable. | Every enabled tool has safety and functional evidence. | Tool capabilities are not uniformly wired. | P0 | SEC-004/005/008, DASH-005 | Registry, policy and execution evidence agree. | Tool matrix and adversarial tests. | OPEN | — |
| FINAL-005 | Persistent execution and recovery verified | PostgreSQL/Qdrant restart persistence is verified; jobs are not durable. | Jobs, agents, metadata, vectors and recovery survive defined failures. | Durable execution remains future work. | P0 | PERSIST, DUR, DEP | Recovery matrix passes with no false success. | Kill/restart/failover integration. | DEFERRED | — |
| FINAL-006 | Security and isolation verified | Loopback/API validation and tool restrictions exist; no auth/RBAC/sandbox. | Security controls are tested for deployment threat model. | Production security is out of current scope. | P0 | SEC-001..008 | Security review has no open P0/P1 blockers. | Threat-model, penetration and isolation tests. | DEFERRED | — |
| FINAL-007 | Technical debt closure audit | This register is being introduced now. | All issues have current status, evidence or explicit external blocker. | No permanent register existed before this phase. | P0 | All issues | Audit reconciles code, docs, tests, deployments and issues. | Phase 8 checklist and signed review. | IN_PROGRESS | — |
| FINAL-008 | Reproducible benchmark reports | Benchmark infrastructure exists, but complete persistent performance reports do not. | Reports include dataset/hash, environment, versions, metrics and failures. | Benchmark evidence is distributed across existing runners. | P1 | PERSIST-003, PERF-001..005 | Reports can be regenerated from versioned inputs. | Re-run benchmark from clean environment. | DEFERRED | — |
| FINAL-009 | External blockers explicitly documented | GPU and hosted provider limitations are recorded in historical checkpoints. | Every blocker has owner, evidence, safe workaround and next decision. | External account/hardware state is not controlled by the repository. | P0 | PERF-008, DASH-008 | No completion claim hides an external blocker. | Final debt audit and environment report. | IN_PROGRESS | — |

## Audit notes at Phase 4C entry

- Phase 4B is complete for its scoped PostgreSQL/Qdrant persistence acceptance; it is not complete product integration.
- Current agent runtime facts: calculator and filesystem are registered by default; Python requires explicit opt-in; Browser is not registered because no search provider is configured.
- The Agents page currently reads a historical evaluation snapshot rather than running an interactive agent workflow.
- Routing is catalog-based. Local Ollama routes are enabled; hosted routes remain gated by credentials and explicit free-eligibility verification.
- Phase 4C must review `DIST-*` issues before implementation and update their statuses at phase closure.

## Closure B implementation audit - 2026-12-25

The provider answer contract is implemented and deterministically verified.
Streaming carries provider completion metadata separately from visible answer
success, including finish reason, actual model and reasoning-token usage.
Empty visible output is an error and is never persisted as an assistant answer.
Historical file coverage is validated by the migration audit: 17/17 current
sources are parseable and classified; typed Chat/RAG/dataset import is
available and other legacy families are retained as artifact references.

Closure B evidence is complete: the final deterministic suite passed `1117
passed, 17 deselected, 2 warnings in 106.49s`; two post-fix bounded OpenRouter
free requests preserved reasoning-only completion metadata and no empty
assistant answer was published. The first request exposed the null-content gap
and was followed by the deterministic fix. Groq free entitlement and Ollama GPU inference remain
blocked external conditions. Broader Phase 4E debt remains tracked in its
existing rows and is not closed by this provider-contract milestone.

## Phase 5/6 evidence update — 2026-12-26
- `SEC-001` identity/RBAC: **IN_PROGRESS** — migration, protected login/logout/API-key tests and password/JWT checks pass; full endpoint authorization matrix remains.
- `SEC-002` tenant isolation: **IN_PROGRESS** — Chat paths and two-tenant negative test pass; datasets, jobs, artifacts, traces and vector filters require repository-wide audit.
- `SEC-003` unsafe execution: **BLOCKED** — Python remains disabled because restricted in-process exec is not a sandbox.
- `SEC-004` browser/SSRF: **IN_PROGRESS** — URL validator blocks private/metadata destinations; no backend is enabled and redirect integration is pending.
- `SEC-005` audit/observability: **IN_PROGRESS** — auth audit, bounded metrics and optional request spans exist; collector/exporter and tamper-evident retention are unverified.
- `DEP-001` container deployment: **IN_PROGRESS** — non-root images and isolated Compose exist; build/startup not executed in this checkpoint.
- `DEP-002` CI: **RESOLVED** — hosted run `51986292513` passed deterministic tests, compile, pip-audit with the narrow documented Pillow exception, OSV CPU-torch audit and Compose config.
- `DEP-003/004` backup and DR: **IN_PROGRESS** — explicit scripts and runbook exist; synthetic restore and measured recovery remain pending.

## 2026-12-26 Closure C-F debt audit

- **Closed with evidence:** durable agent safe-boundary snapshots, compatible
  restore, stable tool-call identity, trajectory retrieval/listing and stale
  checkpoint publication fencing; shared API-mode catalog/runs/jobs/agent
  clients; PostgreSQL conversation row locking; artifact metadata inspection
  and non-destructive reconciliation. Focused tests and the full deterministic
  suite are recorded in `STATE.md` and `PHASE4E_ACCEPTANCE.md`.
- **Still open, not silently deferred:** complete browser/AppTest page
  regression (DASH/FINAL-002); Groq account-specific free entitlement and
  Ollama GPU runtime (external blockers); cross-store atomicity and broad load
  testing (DIST/PERSIST/PERF); arbitrary exactly-once external agent side
  effects; production authentication/sandboxing, which remain outside this
  phase. Each remains assigned to its existing issue/target phase.
- **Closure evidence:** full deterministic `1121 passed, 17 deselected, 2
  warnings in 109.69s`; infrastructure status reported PostgreSQL, Alembic
  head, Qdrant, Redis, API, worker and Streamlit readiness. No paid or new
  hosted request was used. The isolated PostgreSQL agent verifier also passed
  crash recovery and no-duplicate-tool-step evidence.
