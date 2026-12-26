# ROADMAP.md — LLMOps Lab

Status legend: [x] implemented/reported verified at a historical checkpoint; [ ] pending or incomplete. See STATE for exact evidence. Priorities are a proposed sequencing, not committed dates. Owner's constraints: local-first, free API models only, all features provider-neutral, incremental implementation.

## Completed foundation
- [x] Provider ABC, Ollama adapter, common generation result, gateway, run logging and traces.
- [x] Dataset management, deterministic/semantic evaluation, judge and calibration.
- [x] Prompt experiments, model benchmark, baseline regression and quality gates.
- [x] Static/adaptive red team, defense pipeline, judge, multi-model reporting.
- [x] Model registry, preferred/constraint routing and routing dashboard.
- [x] Agent planner/parser/runtime, tool registry, calculator/Python/filesystem/browser abstraction, trajectory evaluation.
- [x] Streamlit operations console and normal Chat, RAG Chat.
- [x] RAG loading/chunking/embeddings, dense/BM25/RRF, reranking, context, citations and generation.
- [x] RAG retrieval/generation evaluation, unified evaluation, multi-model benchmark and tracking.
- [x] OpenRouter adapter (mocked tests), provider rate limiter, gateway factory migration, configurable RAG benchmark judge.

## P0 — Active provider expansion
- [ ] Verify Groq free developer entitlement, current models, quotas and no paid fallback; distinguish list pricing from free quota. Verify OpenRouter free catalog and key status too. No live paid calls.
- [x] Add Groq config and mocked adapter tests; use common result and explicit error handling; register in gateway. Avoid unnecessary SDK dependency. Free-only model allowlist is enforced.
- [x] Config sub-step complete: `Settings` reads `GROQ_API_KEY` and uses `https://api.groq.com/openai/v1`; no quota values were invented. Adapter and registration are implemented.
- [x] Configuration consumers use environment-backed `Settings` for provider/model defaults, hosted endpoints, Ollama host, rate limits, and run-log path.
- [x] Normalize common generation parameters and responses across providers: legacy token aliases, supported-option rejection, typed configuration/HTTP failures, usage/finish/actual-model metadata, and focused mocked tests. Provider-specific reasoning controls remain explicit rather than silently translated.
- [x] Implement a catalog-backed, free-policy-aware, enabled/key-aware model selection mechanism. Unknown hosted account eligibility and benchmark quality/latency remain explicit metadata states.
- [x] Share OpenRouter limiter state across gateway instances in one process, ensure thread safety and bounded wait, and handle typed 429/retry-after/transient failures with bounded retries. Distributed quota storage remains future work.
- [x] Verify the gateway path and independent provider/model role propagation across the implemented service matrix; mocked mixed-role coverage and catalog-backed selection pass. Full runtime coverage and hosted smoke tests remain pending.
- [x] Add benchmark dataset hashes, explicit failed cases and compatible provider/model performance profiles for routing. Live benchmark evidence is still absent; static demo metadata remains clearly labeled.

Exit criteria: adapters pass focused tests; no provider-specific leakage; free-only policy verified; all relevant features accept configured model pairs; real calls only with explicit free entitlement; full regression suite recorded.

## P0 — Agent correctness and safety (before enabling arbitrary remote tool use)
- [x] Fix parser false FINAL/TOOL_CALL detection with exact line-delimited protocol selection, strict JSON field validation, and regression tests for reasoning-only/conflicting output.
- [x] Fix ChatService failure handling for None output; preserve actual error and no false success. Agent run/trace correlation remains pending.
- [x] Audit and test max steps/calls, timeout reporting, tools_enabled, output caps, and final-after-last-tool behavior. Underlying timed-out threads are explicitly documented as not forcibly terminated.
- [x] Verify calculator and filesystem guards; Python execution is disabled by default and requires explicit trusted-local opt-in. It is not a secure sandbox.
- [ ] Add native structured tool calling where supported, strict text fallback elsewhere; validate arguments and tool permissions. Add sandboxed execution with resource/network/filesystem limits and approval for writes.
- [ ] Wire real browser search provider only when selected, with permissions and free-cost controls; test injection in retrieved tool content.

Exit criteria: no false successful parsing, explicit failure paths, bounded execution, trajectory correlation, tool-specific integration evidence.

## P1 — Evaluation and retrieval maturity
- [ ] Expand representative datasets (answerable/unanswerable, exact identifiers, paraphrases, long docs, conflicting sources, multi-turn queries); version and hash them.
- [ ] Run ablations: fixed vs recursive vs semantic; dense vs BM25 vs hybrid; with/without reranking; top-k and context budget. Compare recall/precision/RR, faithfulness, correctness, latency.
- [ ] Calibrate judges on independent human-labeled cases; report agreement/error, model/version, prompt, uncertainty and bias. Include benign red-team false-positive cases.
- [ ] Add persistent vector store behind existing interface; evaluate ANN recall/latency, metadata filters and incremental indexing. Cache embeddings/index by document/model/version. Use actual tokenizers when available.
- [ ] Improve security testing with explicit attack objectives, semantic success criteria, defense-on/off comparable runs and separate error counts; add RAG/agent injection tests in controlled fixtures.

## P1 — Operational readiness and UI
- [x] Verify Routing and Red Team pages through Streamlit health and browser checks; remaining pages and visual regression are still manual follow-up.
- [x] RAG Chat exposes and persists the same key-aware provider/model route selection as Chat; mixed-role propagation is covered by mocked matrix tests.
- [ ] Add benchmark/experiment UI views if needed; show model/provider, dataset version, target/judge, metrics, latency and failure counts. Avoid misleading aggregate rates.
- [ ] Correlate end-to-end request, retrieval, reranking, generation, agent tools and evaluation spans; add redaction/retention and error categorization.
- [ ] Clean dependencies (stdlib entries, optional packages, PDF/DOCX requirements), pin compatible environment, document setup and integration markers. Add reproducible Docker setup and CI unit/regression gates; real inference jobs opt-in.
- [x] Run final deterministic suite; 1063 passed, 6 deselected in 102.99s. The real RAG/Ollama test is explicitly marked integration and remains GPU-runtime-blocked by CUDA initialization; CPU-only Ollama execution was separately demonstrated.

## P2 — Portfolio and production evolution
- [ ] Update README with architecture, reproducible setup, demo screenshots, verified metrics, limitations and example workloads.
- [ ] Prepare Director-level demo: model routing, RAG hybrid evidence, evaluation/benchmark comparison, agent trajectory, defense-on/off red team, trace inspector. Use LEARNING for technical questions.
- [ ] Consider authenticated API and multi-user frontend only after core reliability; shared quota store, durable queue, persistent DB, centralized telemetry, secret manager, tenant isolation and SLOs are production extensions, not prerequisites for local demo.

## Milestone reporting
At each checkpoint: goal, changed paths, test command/result, actual metrics, limitations, commit (if authorized), next single action. Update STATE and check items only when evidence exists. No artificial deadlines or scope expansion without owner agreement.

## Phase 2 closure status
- [x] Deterministic provider, safety, routing, red-team, tracking, dashboard-data and mixed-role validation completed.
- [x] Local Ollama service/CPU diagnostic separated from the unresolved GPU runtime failure.
- [ ] Hosted Groq/OpenRouter smoke tests require manual account entitlement and explicit authorization; no live request was made.
- [ ] Phase 3 Production API Architecture is the next phase and must be separately authorized; no Phase 3 infrastructure is included in this checkpoint.

## Phase 3 implementation checkpoint
- [x] FastAPI application factory, lifespan, versioned routes, OpenAPI, dependency container, correlation middleware and standardized error responses.
- [x] Health/readiness, catalog, routing, Chat, RAG conversation/document lifecycle, agent, deterministic evaluation, jobs and observability endpoints.
- [x] Process-local bounded jobs with truthful cancellation semantics and shutdown cleanup.
- [x] API security baseline: loopback startup documentation, request validation, upload bounds, hosted policy preservation and unsafe-agent-tool restrictions.
- [ ] Durable jobs, authentication, distributed quotas, multi-worker state, persistent API metadata and unrestricted public deployment remain future production work.
- [x] Final deterministic validation after API work: 1071 passed, 6 deselected in 110.60s; no hosted calls.

## Phase 3B implementation checkpoint
- [x] Dataset API with safe identifiers, create/list/get/latest/version, metadata, case counts, hashes and duplicate-version conflicts.
- [x] Job transition guards, bounded lifecycle events, correlation IDs, queue saturation mapping, truthful cancellation and SSE progress endpoint.
- [x] Process-local evaluation-job idempotency with equivalent duplicate reuse and conflicting-payload 409.
- [x] RAG conversation deletion and document metadata listing.
- [ ] Benchmark, experiment, regression and red-team submission APIs remain to be exposed.
- [ ] Native provider token streaming and API-backed Streamlit mode remain incomplete because the current gateway/provider contract is synchronous and the dashboard has no API client abstraction.

## Final Phase 3 implementation checkpoint
- [x] Standard benchmark, prompt experiment, regression, static red-team and adaptive red-team job APIs reuse existing runners.
- [x] RAG benchmark and RAG unified evaluation job routes accept explicit cases/chunks and independent judge/model roles.
- [x] Semantic/judge evaluation selection, judge calibration jobs and agent run/trajectory/evaluation retrieval are exposed.
- [x] Provider-neutral stream events, native Ollama/OpenAI-compatible adapter streaming, gateway inference semaphore, Chat streaming and RAG retrieval-before-generation streaming are implemented.
- [x] Explicit API-backed Chat execution mode uses `LLMOPS_EXECUTION_MODE=api` and `LLMOPS_API_BASE_URL`; no silent embedded fallback.
- [ ] API-backed RAG UI, full benchmark/experiment UI views and durable/distributed infrastructure remain deferred.
- [x] Phase 4A foundation: explicit file/PostgreSQL backend selection, SQLAlchemy repositories for chat, RAG metadata, datasets and schema-level run metadata, Alembic initial migration, Compose development service and safe dataset import utility. PostgreSQL runtime verification remains blocked until the driver/daemon are available.

## Phase 4B persistent vector retrieval checkpoint

- [x] Backend-neutral vector-store contract with explicit in-memory and Qdrant adapters.
- [x] Qdrant Compose service with loopback ports, health check and named persistent volume.
- [x] Alembic `0002_phase4b_vector_metadata` for normalized RAG document/chunk metadata, hashes, embedding compatibility and index status.
- [x] Idempotent ingestion with compatible embedding reuse, stale-vector deletion, document scoping and PostgreSQL metadata.
- [x] Persistent dense retrieval; existing BM25, RRF and reranking remain reusable service stages.
- [x] Read-only PostgreSQL/Qdrant reconciliation and exact-versus-HNSW comparison support.
- [x] API-backed RAG Chat dashboard upload/query path and readiness checks without silent backend fallback.
- [x] Deterministic adapter/repository tests and real isolated PostgreSQL/Qdrant integration tests.
- [ ] Distributed workers, atomic cross-store commit protocol, durable jobs, vector quantization and Phase 4C capabilities remain out of scope.

## Phase 4C distributed coordination checkpoint

- [x] Before implementation, every `DIST-*` issue was reviewed in [TECHNICAL_DEBT.md](./TECHNICAL_DEBT.md); dependencies and acceptance criteria were audited.
- [x] Redis Compose infrastructure, explicit local/Redis backend selection, atomic rate limits, leased permits, shared cooldowns, embedding/retrieval caches, invalidation and stampede protection are implemented.
- [x] Real Redis multi-client, multi-process, lease-expiry, cache invalidation, outage and readiness tests pass; local mode remains covered by deterministic tests.
- [x] The register is updated with implementation files, evidence and remaining limitations. `DIST-006` remains `IN_PROGRESS` because controlled cross-store repair is still `PERSIST-010` scope.
- [x] Phase 4C did not absorb Phase 4D/4E/5/6/7/8 work. Durable workers, shared jobs, repair queues and security controls remain assigned to their target phases.

Phase 4C does not claim complete multi-worker application safety: it provides
coordination primitives used by the gateway and RAG caches, while jobs,
idempotency, PostgreSQL/Qdrant dual writes and result persistence remain
process-local or future work.

## Phase 4E — complete functional integration and persistence closure

Phase 4E is the planned closure phase for the product's functional integration
and durable application metadata. It is broader than Phase 4B vector
persistence and must close or explicitly block the dashboard, result-storage,
reconciliation, API-mode, agent-runtime and multi-worker integration gaps before
the platform can claim functional completion.

Acceptance gates for Phase 4E:

- [ ] Dashboard and model integration issues `DASH-*` are resolved or have explicit external blockers.
- [ ] Evaluation, benchmark, experiment, regression, red-team, agent and trace persistence issues `PERSIST-*` are resolved or explicitly deferred with evidence.
- [ ] PostgreSQL/Qdrant reconciliation has controlled, auditable repair behavior.
- [ ] API-backed dashboard integration and regression tests cover all supported pages.
- [ ] Model/provider enablement reasons and free-only eligibility evidence are visible and truthful.
- [ ] Multi-worker consistency gaps have documented guarantees and verification results.
- [ ] `TECHNICAL_DEBT.md` receives a closure audit before Phase 4E acceptance.

Phase 4E does not automatically include Phase 5 security hardening, Phase 6
deployment/DR, Phase 7 performance research or Phase 8 final acceptance. Those
issues remain registered with their assigned targets.

## Phase 4D durable jobs and distributed workers checkpoint

- [x] Added `0003_phase4d_durable_jobs` with normalized jobs, attempts, events, durable idempotency and worker heartbeat tables.
- [x] Added explicit `LLMOPS_JOB_BACKEND=local|postgresql`; local `JobManager` remains available and PostgreSQL mode does not fall back after failure.
- [x] Added an allowlisted JSON operation registry for evaluation, benchmark, RAG benchmark/evaluation, calibration, experiment, regression, red-team and agent jobs, plus synthetic verification workloads.
- [x] Added independent Windows-compatible `python -m app.worker` with configurable concurrency, polling, heartbeats, lease renewal, owner-checked completion, retries and expired-lease recovery.
- [x] Added durable idempotency, queue capacity, cancellation requests, progress/events and SSE event IDs.
- [x] Real PostgreSQL tests verify restart persistence, atomic distinct claims, worker process execution and forced-process termination recovery. Deterministic state-machine/idempotency/retry tests pass.
- [ ] Full domain result persistence, controlled PostgreSQL/Qdrant repair, durable agent trajectory repositories, dashboard integration and distributed observability remain Phase 4E or later. Provider-side exactly-once execution is not claimed.

Phase 4D uses PostgreSQL as the authoritative job store. Redis remains the
coordination layer for quotas, inference permits and cooldowns, not the job
source of truth. Claiming uses short transactions with `FOR UPDATE SKIP LOCKED`;
inference runs outside transactions and result publication is fenced by worker
identity, ownership token and generation.

### Phase 4E implementation checkpoint — 2026-12-25

- Added cached read-only Ollama discovery, catalog refresh, enablement reasons and provider/tool failure taxonomy.
- Added Alembic revisions `0004`–`0006` for trace/span/event, artifact, agent trajectory/checkpoint and normalized operation-result persistence.
- Added explicit dry-run/document-scoped Qdrant repair with cache invalidation and incomplete-generation protection.
- Added explicit API-backed interactive Agents mode with runtime-derived capabilities; embedded mode remains available.
- Verification: deterministic `1104 passed, 17 deselected, 2 warnings in 98.59s`; read-only loopback probes reached PostgreSQL, Qdrant, Redis and Ollama; Ollama `/api/tags` returned three real model records.
- Phase 4E is not fully accepted: hosted eligibility, full dashboard matrix, historical importers, isolated Phase 4E migration/restart run, full multi-worker domain concurrency, provider interruption and GPU inference remain unverified or blocked.
## Phase 4E acceptance closure status — 2026-12-25

The current Phase 4E checkpoint includes real isolated PostgreSQL migration,
Qdrant reconciliation and Redis coordination evidence. Benchmark checkpoint
reuse is connected to the durable worker operation path, and incomplete RAG
index generations are rejected before retrieval. The phase remains partial
until the acceptance matrix in `PHASE4E_ACCEPTANCE.md` is closed with runner,
dashboard and historical-import evidence. Phase 5 has not started.

### Phase 4E Closure A — runner persistence and checkpoint recovery

- [x] Added `0007_phase4e_case_results` and verified upgrade from `0003` in an
  isolated PostgreSQL database with preserved Phase 4D records.
- [x] Integrated shared per-case checkpoint context into evaluations,
  calibration, RAG evaluation/benchmarks, experiments, regression and static
  red-team runners; adaptive stateful replay remains explicitly restricted.
- [x] Fenced result and trajectory publication by durable worker ownership;
  completion is attempted only after domain persistence.
- [x] Added bounded result retrieval APIs for aggregate and case records.
- [x] Verified forced independent-worker termination and recovery with a
  deterministic benchmark: completed case reuse, remaining-case execution,
  duplicate prevention and aggregate reconstruction all passed.
- [ ] Real PostgreSQL execution/restart evidence for every non-benchmark runner,
  safe agent step recovery and exactly-once external provider execution remain
  limitations and are not silently marked complete.

### Phase 4E Closure B - provider answer contract and historical coverage

- [x] Preserve requested versus resolved model identity, provider finish reason,
  usage and reasoning-token usage through generation and API contracts.
- [x] Treat provider completion separately from visible answer success; reject
  reasoning-only/empty assistant output and avoid persisting empty answers.
- [x] Audit current historical JSON/JSONL/document sources and provide typed
  imports or controlled artifact-reference preservation.
- [x] Final deterministic and authorized free-tier streaming evidence is
  recorded for Closure B; broader Phase 4E gates remain separate.

### Phase 4E Closures C-F - 2026-12-26

- [x] Durable agent checkpoints, safe restoration, cancellation semantics,
  trajectory retrieval and stale-owner fencing use the existing PostgreSQL
  backend.
- [x] API-mode dashboard clients share model, routing, run, job and agent
  history contracts; Chat and RAG use explicit API mode without silent
  embedded fallback.
- [x] Conversation row locking, artifact metadata reconciliation and safe
  filesystem-first deletion were verified with focused tests.
- [x] Acceptance matrix, runner evidence and state evidence were updated. Full
  deterministic validation passed `1121 passed, 17 deselected, 2 warnings`.
- [ ] Browser-level dashboard regression, Groq entitlement, Ollama GPU and
  cross-store atomicity remain explicit limitations; Phase 5 is not started.

## Phase 5/6 implementation checkpoint
- [x] Protected identity foundation, password hashing, JWT validation/revocation, API-key hashing, RBAC dependencies and audit records.
- [x] Chat tenant ownership and two-tenant negative access test.
- [x] Request hardening, bounded metrics, optional OpenTelemetry, SSRF validation and high-risk tool fail-closed policy.
- [x] Non-root Docker images, isolated Compose deployment, CI workflow, optional Prometheus/Grafana and backup/DR tooling.
- [ ] Full resource-wide tenant audit, hosted CI rerun, credentialed Prometheus scrape and isolated Python sandbox remain unverified.
- [x] Actual phase56 image build/deployment, PostgreSQL restore, Qdrant snapshot recovery and Redis restart recovery were verified with synthetic data on 2026-12-26.
\n+The 2026-12-26 Phase 5/6 continuation is conditional. RAG object access and local/durable job ownership now have focused two-tenant SQLite evidence, and operation-result ownership has forward migration 0009. Docker Desktop's Linux engine was unavailable for PostgreSQL/Qdrant/Redis, Compose, observability and restore verification; see PHASE5_6_ACCEPTANCE.md.
