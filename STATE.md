# STATE.md — LLMOps Lab handoff

## Checkpoint and evidence

The 2026-12-26 continuation added tenant-scoped SQL repository methods for
conversations, datasets and RAG metadata, a trusted tenant filter/write guard
for Qdrant payloads, repository negative tests, and a reproducible retrieval
baseline report. Focused persistence verification passed `7 passed in 5.98s`.
The repository remains conditionally accepted: the complete real PostgreSQL,
Qdrant and Redis two-tenant matrix, credentialed Prometheus scrape, safe Python
sandbox, browser transport, hosted entitlement and GPU inference are not
closed.

Updated 2026-12-26 after CI and isolated Phase 5/6 infrastructure verification.
The confirmed CI dependency and Compose interpolation defects are fixed:
standard-library entries and unavailable `bleurt`/`notebooks` distributions were
removed, CPU-only PyTorch is constrained, and CI supplies synthetic validation
secrets. A clean Docker build produced API, worker and dashboard images; the
isolated Compose project reached API/worker/Streamlit readiness, Alembic 0009,
JWT bootstrap, authenticated models, PostgreSQL restore, Qdrant snapshot/recovery
and Redis AOF restart evidence. Hosted CI run `51986292513` passed on commit
`ad4b194`, including deterministic tests, pip-audit with the approved narrow
Pillow exception, OSV CPU-torch verification and Compose validation.
Updated 2026-12-24 after implementation and deterministic validation. The working tree contains prior uncommitted provider/agent changes plus this checkpoint's generation-contract, catalog, limiter/retry, parser, Chat failure, test-classification, and documentation changes. No real hosted model/API request was made. Groq account entitlement and exact quotas remain unverified.

## Resume here
Provider expansion is now hardened through the deterministic layer. Hosted adapters normalize common aliases, reject unsupported options, classify typed failures, and preserve response metadata. The catalog is key-aware and records free-eligibility provenance without claiming account verification. Do not make real requests until account-level free eligibility, current model access and quotas are confirmed. Next: add explicit mixed-role target/judge/attacker tests and perform manual dashboard validation.

## Environment
- Repo: `C:\Users\suman\Projects\llmops-lab`; Windows 11, PowerShell, `.venv`, Python 3.14.3 (`py` 3.14.2), Git 2.51.1.
- Intel i5-10300H, 4C/8T; 16 GB DDR4; GTX 1650 4 GB; driver 592.82; reported CUDA 13.1; 512 GB storage (~286 GB free at inspection).
- Ollama 0.34.0, `http://localhost:11434`; local `qwen3:4b` (~2.5 GB), `llama3.2:3b` (~2 GB). Qwen observed ~11–14 tok/s, 4096 context, mixed CPU/GPU. No separate CUDA toolkit required just for Ollama.
- OpenRouter settings: `OPENROUTER_API_KEY`, `https://openrouter.ai/api/v1`, local policy 20 RPM / 50 requests per rolling day. These are configured limits, not verified current provider entitlement. A test-key was used in PowerShell; real credentials not confirmed. Never print keys.

## Historical Git checkpoints
| Commit | Milestone |
|---|---|
| b062971 | Build model routing system |
| b12c0c8 | Build agent runtime and tools |
| 92861e2 | Build agent trajectory evaluation |
| 5f56074 | Build observability dashboard and harden red team defense |
| f5cb379 | Complete multi-model red team dashboard |
| e590b9b | Add Chat and RAG platform capabilities |
| 17dc743 | Build RAG evaluation and unified benchmarking |
| da2e0c0 | Add RAG multi-model benchmarking and tracking |

All above were reported pushed. Agent-chat integration and provider/rate-limiter changes were reported uncommitted. Verify with `git status --short` and `git log -5 --oneline` before assuming this remains true.

## Verification history
| Scope | Reported result |
|---|---|
| Full suite before tracking | 856 passed |
| Full suite after benchmark/tracking | 1016 passed, 0 failed (~15m18s) |
| Real benchmark integration | ~15m19s, 20 model/judge calls |
| Chat + planner + runtime | 31 passed |
| Agent parser | 16 passed |
| Agent runtime | 10 passed |
| OpenRouter provider | 3 passed (mocked) |
| Gateway | 7 passed |
| Rate limiter / factory configuration | 5 / 1 passed |
| Config | 2 passed |
| Config after environment-backed settings | 3 passed in 0.09s |
| Config/provider/RAG consumers | 45 passed in 41.10s |
| Regression selection | 69 passed, 964 deselected |
| RAG benchmark pipeline | 1 passed (latest ~11.92s) |
| RAG Chat service / Chat service | 8 / 13 passed |

No new full suite was reported after all provider changes. Dashboard acceptance: Chat calculator returned 1000 via llama3.2:3b; Agents showed one successful run, one calculator call, two steps, deterministic PASSED, judge 1.00. RAG Chat answered a small uploaded project description correctly. Runs inspector showed run/trace/spans/events; example qwen run 42.50s, 390 prompt and 315 completion tokens, 10.76 tok/s. Evaluations page showed 8 calibration cases and one passing regression case. Dashboard historical totals: 388 runs, 332 successes, 85.6%, 40.0s mean; not a current SLA. Routing and Red Team UI acceptance still pending.

## Active implementation facts
- `app/models/openrouter_provider.py` and `app/models/groq_provider.py`: HTTPX chat-completions adapters with common option normalization, typed HTTP/configuration errors, usage/finish/actual-model metadata, and mocked tests. Real API smoke tests remain pending.
- `app/models/catalog.py`: authoritative configured model catalog; dashboard routing derives its registry from this catalog. Local illustrative quality/latency metadata is labeled as such; hosted values remain unknown.
- `app/models/factory.py`: gateway construction uses shared process-local OpenRouter limiter state. Limiter acquisition is thread-safe and bounded; gateway retries only typed transient failures within configured retry count.
- `app/dashboard/routing_data.py`: two Ollama routes (Qwen priority 10, quality .90, latency 15000ms; Llama priority 8, quality .80, latency 18000ms). Values are manually configured, not proven benchmark measurements. Demo request .80 minimum / 20000ms maximum. Main computes summary even on other pages.
- `app/rag_benchmark/pipeline.py`: shared retrieval stack; configurable judge_provider and judge_model, default Ollama Qwen. Target pairs propagate through generation config.
- `app/agent/factory.py`: calculator, Python, filesystem registered; browser abstraction not wired. Planner supports per-call provider/model override. Tool schemas added. Chat agent mode defaults num_predict=2048.
- `app/core/config.py`: loads `.env`; provider/model, endpoints, rate limits and run-log path are environment-backed with safe defaults. No Groq quota values are configured because account-specific limits remain unverified.
- `app/dashboard/data.py`, `app/rag_chat/*`, `app/rag/generation/models.py`, `app/rag_benchmark/pipeline.py`, `app/rag_evaluation/llm_judge.py`: duplicated global provider/model and run-log defaults now use `Settings`.

## Known bugs and risks (do not lose these)
1. Agent parser now requires exactly one line-delimited protocol action, validates tool fields, and rejects incidental/conflicting markers. Native structured calls and broader tool protocol support remain future work.
2. ChatService now rejects unsuccessful/empty AgentResult output before persisting an assistant message. Agent run/trace correlation remains incomplete because AgentResult does not yet carry gateway IDs.
3. Python tool initially received `expression` instead of `code`; schema-aware prompt fixed description but real Fibonacci test still failed (truncated JSON at 1024 tokens; false FINAL at 2048). Calculator smoke passed; Python/filesystem real end-to-end not yet established.
4. Restricted exec is not a security sandbox. Runtime config includes timeout/tools_enabled/output caps but enforcement needs auditing. Tool call limit may prevent a final answer after last permitted call. Browser has no real search backend.
5. Provider option normalization, response validation, typed HTTP errors, bounded transient retry, shared process-local limiter state, and thread safety are implemented and tested. No distributed quota enforcement; no account-specific Groq limiter is configured because quotas remain unverified.
6. RAG in-memory index and naive token estimates limit scale; benchmark metadata not automatically fed to router. Citation presence does not prove entailment. Regex security and judge scores are imperfect.
7. Requirements file lists optional/unused packages and stdlib names (`sqlite3`, `asyncio`); dependency installation/reproducibility needs cleanup. No Dockerfile in inspected root; do not claim containerized deployment.

## Useful commands (run individually)
```powershell
git status --short
python -m pytest tests/test_gateway.py -q
$env:PYTHONPATH = (Get-Location).Path
streamlit run app/dashboard/main.py
```

Update this file with date, changed files, test output, unresolved risks and exactly one next action at each checkpoint.

## Latest checkpoint
- Changed paths: `app/core/config.py`, `app/dashboard/data.py`, `app/rag_evaluation/llm_judge.py`, `app/rag_chat/service.py`, `app/rag_chat/models.py`, `app/rag/generation/models.py`, `app/rag_benchmark/pipeline.py`, `tests/test_config.py`, `STATE.md`, `ROADMAP.md`.
- Tests: `.\\.venv\\Scripts\\python.exe -m pytest tests/test_config.py tests/test_dashboard_data.py tests/test_rag_generation_models.py tests/test_rag_chat_service.py tests/test_rag_benchmark_pipeline.py tests/test_generation_models.py -q` -> `45 passed in 41.10s`; earlier config/provider focus -> `7 passed in 0.36s`.
- Follow-up test: `.\\.venv\\Scripts\\python.exe -m pytest tests/test_rag_chat_service.py tests/test_config.py tests/test_openrouter_provider.py -q` -> `15 passed in 0.53s`; the missing-key test now injects keyless settings so `.env` credentials never trigger network access.
- Verification run 2026-12-23: `.\\.venv\\Scripts\\python.exe -m pytest tests -q -m "not integration"` -> `1029 passed, 1 failed, 5 deselected in 203.93s`; the failure was the unmarked real RAG/Ollama test, where llama-server terminated during CUDA shared-object initialization (`CUDA error: shared object initialization failed`).
- Dashboard run 2026-12-23: `streamlit run app/dashboard/main.py --server.headless true --server.port 8501` started at `http://localhost:8501`; `/_stcore/health` returned HTTP 200 with body `ok`. The dashboard process remains running in the terminal session.
- Agent metadata fix 2026-12-23: `AgentResult` now carries the model/provider reported by `PlannerResponse`; Auto agent chat responses no longer fall back to `unknown/unknown`. Focused tests: `24 passed in 1.07s`. Dashboard restarted with the fix and health returned HTTP 200 (`ok`).
- Provider expansion 2026-12-23: added `GroqProvider`, free-only OpenRouter enforcement, Groq/OpenRouter parameter filtering and `num_predict` -> `max_tokens` mapping, gateway registration, key-aware dashboard routes, and mocked provider tests. Focused provider/gateway/routing suite: `20 passed in 3.90s`; static diagnostics found no errors; dashboard health returned HTTP 200 (`ok`).
- RAG Chat integration 2026-12-23: added the shared key-aware provider/model selector to RAG Chat, persisted the selected target per conversation, and passed it into the RAG generation config. Focused RAG Chat/RAG/routing tests: `34 passed in 12.63s`.
- Provider matrix 2026-12-23: existing Chat, RAG, agent, evaluation, benchmark, experiment, regression, red-team, and routing suites passed together: `116 passed in 17.75s`. Routing now exposes all four verified Groq free-plan IDs plus `openrouter/free`; provider/routing regression suite passed `16 passed in 3.90s`, then hosted parameter-contract tests passed `11 passed in 0.52s`.
- External evidence: official Groq rate-limit documentation showed a Free Plan Limits table and states exact limits are organization-specific; no account login or API call was used.
- Unresolved risks: Groq account entitlement, exact quotas, current permitted model IDs, adapter behavior, free-only policy enforcement, and OpenRouter key/catalog status remain unverified.
- Next single action: add cross-provider parameter-normalization tests for supported options and explicit rejection of unsupported reasoning controls.

## 2026-12-24 implementation checkpoint
- Changed paths: `app/models/errors.py`, `app/models/options.py`, `app/models/result.py`, `app/models/openrouter_provider.py`, `app/models/groq_provider.py`, `app/models/gateway.py`, `app/models/catalog.py`, `app/core/config.py`, `app/core/rate_limiter.py`, `app/models/rate_limits.py`, `app/dashboard/routing_data.py`, `app/agent/parser.py`, `app/chat/service.py`, focused tests, and `tests/test_rag_generation_integration.py`.
- Tests: focused reliability/provider suite `67 passed in 3.51s`; catalog/provider/routing suite `14 passed in 1.35s`; mixed evaluation/RAG/benchmark/red-team suite `43 passed in 2.15s`; final deterministic suite `1044 passed, 6 deselected in 85.71s`; static diagnostics: no errors.
- Integration classification: marked the real RAG/embedding/reranking/Ollama test with `@pytest.mark.integration`. It was attempted once and failed because `llama-server` terminated during CUDA shared-object initialization (`CUDA error: shared object initialization failed`); no application fix or hosted call was claimed.
- Reliability changes: common generation option normalization across all three adapters, typed provider errors, usage/finish/actual-model metadata, shared thread-safe bounded limiter, bounded transient retry, strict agent protocol parsing, failed-agent Chat handling, catalog-backed routing, and explicit independent red-team target/judge propagation coverage.
- Unresolved risks: hosted entitlement/quota and live adapter behavior remain unverified; agent timeout enforcement, unsafe Python isolation, browser backend, Routing/Red Team UI acceptance, and mixed-role runtime tests remain pending.
- Next single action: add explicit mixed-provider target/judge/attacker integration tests, then validate the Routing and Red Team dashboard pages manually.

## 2026-12-24 Phase 2B closure checkpoint
- Completed safety hardening: agent tool timeouts are bounded and explicit about non-cancellation, tools-disabled is enforced, execution IDs correlate planner generations with agent runs, Python execution is disabled by default, filesystem size/symlink checks and calculator complexity guards are active.
- Completed red-team reliability: blocked, completed, error and inconclusive outcomes are distinct; provider and judge failures are not counted as attacks or resistance; adaptive mixed-provider tests remain deterministic.
- Completed benchmark evidence bridge: benchmark cases retain success/error status and dataset hash; compatible completed results can produce provider/model PerformanceProfile records and overlay catalog metadata. Incompatible dataset evidence is rejected; unknown metrics remain unknown.
- Completed hosted safety gate: Groq/OpenRouter catalog routes require both a key and explicit *_FREE_ELIGIBILITY_VERIFIED=true. Added opt-in scripts/provider_smoke.py; it requires explicit live-test authorization, verified eligibility, a catalog-enabled route, and makes one small request only. It was not executed.
- Dashboard verification: Streamlit health endpoint returned HTTP 200/body ok; browser verification loaded Routing and Red Team pages. Routing displayed the local ollama/qwen3:4b decision and 7 routes. Red Team displayed model security results and attack/defense metrics with no visible exception.
- Exact tests: focused Phase 2B suite -> 157 passed in 4.82s; full deterministic suite -> 1059 passed, 6 deselected in 87.45s (pytest tests -q -m not integration). Static diagnostics reported no errors in modified implementation files.
- Ollama blocker evidence: Ollama 0.40.25 is running, /api/tags returned HTTP 200 with qwen3:4b, llama3.2:3b and qwen3:8b, and nvidia-smi reported GTX 1650 4 GB / driver 610.91 / 0 MiB used. A bounded ollama run qwen3:4b reproduced llama-server ... 0xc0000409 ... CUDA error: shared object initialization failed. This remains an environment/runtime blocker; no drivers or system configuration were changed.
- Hosted verification remains pending: no Groq/OpenRouter request was made because account entitlement, zero-cost eligibility and quota were not independently verified. No paid request was made.
- Remaining risks: Python opt-in is trusted-local only and not a secure sandbox; executor timeouts cannot forcibly terminate underlying threads; browser search remains unavailable without an injected provider; process-local rate limiting is not distributed; the real Ollama integration test remains hardware-blocked; full feature-by-feature mixed-provider runtime coverage is not yet exhaustive.
- Current Git state: uncommitted changes are preserved; no commit or push was performed. An existing untracked code files.zip was not touched.
- Next single action: if desired, manually verify free account entitlement and run the guarded hosted smoke test; otherwise continue with dashboard/data-layer and mixed-role feature-matrix expansion.

## 2026-12-24 Final Phase 2 closure
- Mixed-provider feature matrix: added tests/test_phase2_mixed_provider_matrix.py. It verifies independent evaluation target/judge, RAG generation/judge, benchmark target, prompt experiment target, regression target, and judge calibration roles through mocked gateway/pipeline calls. Existing adaptive red-team and agent trajectory coverage was retained rather than duplicated.
- Focused closure tests: 98 passed in 5.29s, including mixed matrix, dashboard data, evaluation, RAG judging, benchmark, experiments, regression, red team, adaptive red team and routing.
- Final deterministic validation: .venv/Scripts/python.exe -m pytest tests -q -m not integration -> 1063 passed, 6 deselected in 102.99s (0:01:42). The added matrix tests increased the prior deterministic count by four. No integration test was weakened or deleted.
- Dashboard matrix: actual Streamlit entry point loaded Chat, RAG Chat, Dashboard, Runs, Evaluations and Agents in the browser with zero visible exceptions. Existing Routing and Red Team browser checks remain valid. Health endpoint returned HTTP 200/body ok. No page navigation triggered a new model inference.
- CPU Ollama diagnostic: launched a separate process-local server on 127.0.0.1:11435 with OLLAMA_LLM_LIBRARY=cpu; qwen3:4b loaded and /api/generate returned HTTP 200 in 11.735 seconds. The 8-token response exhausted its budget during reasoning, so this confirms CPU service/model execution only, not answer quality. The temporary server was stopped and no persistent system setting changed.
- Runtime distinction: Ollama service health is good; CPU inference health is demonstrated; GPU inference remains blocked by the reproduced 0xc0000409 / CUDA error: shared object initialization failed; application deterministic integration is healthy outside that external runtime.
- Hosted readiness: scripts/provider_smoke.py requires LLMOPS_LIVE_PROVIDER_TEST, provider/model variables, a provider API key, the provider free-eligibility flag, an enabled catalog entry, and uses max_tokens=16 plus a 20-second timeout. It was not executed. No hosted request or paid request was made.
- Phase 2 status: software implementation and deterministic validation are complete for the scoped acceptance criteria. Hosted provider verification remains external/manual; GPU Ollama verification remains environment-blocked; trusted-local Python and browser search remain intentionally constrained.
- Phase 3 readiness: repository is ready for a separately authorized Production API Architecture phase. No Phase 3 infrastructure was started.
- Recommended checkpoint commit message: Close Phase 2 provider integration, safety, and validation gaps.

## 2026-12-24 Phase 3 API architecture checkpoint
- Added FastAPI modular-monolith transport under app/api with application factory, lifespan cleanup, OpenAPI/Swagger, versioned routes, dependency injection, correlation middleware and stable machine-readable errors.
- Added API resources for health/readiness, catalog models, routing decisions, Chat conversations/messages, RAG conversations/document uploads/RAG messages, agent runs/tools, deterministic evaluations, process-local jobs, and paginated runs/traces/metrics.
- Added bounded process-local JobManager. It exposes truthful queued/running/succeeded/failed/cancelled states, capacity backpressure and shutdown cleanup. Jobs are not durable and do not survive process restart.
- Added API tests in tests/test_api.py: startup/OpenAPI, health, catalog, routing, Chat lifecycle, provider/validation errors, agent safety policy, job lifecycle, RAG upload limits/lifecycle and evaluation identity propagation.
- API focused result: 8 passed in 3.25s. Final deterministic result: 1071 passed, 6 deselected in 110.60s (0:01:50). Two Starlette/httpx deprecation warnings were emitted by the installed TestClient compatibility layer; no failures occurred.
- Actual Uvicorn smoke: application startup completed; GET /health/live -> 200; GET /health/ready -> 200; GET /openapi.json -> 200; GET /api/v1/models -> 200; graceful shutdown completed.
- New dependencies: requirements.txt declares fastapi>=0.110,<1.0 and uvicorn>=0.27,<1.0. Installed environment versions observed: FastAPI 0.141.1, Uvicorn 0.52.4, Pydantic 2.13.5.
- Security boundary: API is documented for loopback binding, validates payloads, bounds uploads to 5 MiB, validates text encoding and PDF/DOCX signatures, cleans up parse failures, does not expose Python/browser tools, prevents arbitrary tool registration and preserves hosted free-eligibility gates. It is not public-deployment ready without authentication, durable state and distributed controls.
- Remaining Phase 3 work: expose additional long-running benchmark/experiment/regression/red-team submissions through jobs where needed; add native streaming only where providers genuinely support it; add richer RAG retrieval response contracts; improve TestClient dependency compatibility; add authentication and durable/distributed infrastructure only in later authorized production work.
- Phase 3 status: foundational API architecture is implemented and verified. The repository is ready for the next incremental API expansion, but not for unrestricted public deployment.
- Next single action: review and authorize the recommended checkpoint commit; do not commit automatically.

### Phase 3B reliability slice — 2026-12-24
- Added dataset API routes/schemas with validated names/versions, hashes, metadata, case counts and duplicate-version conflicts; storage rejects unsafe identifiers.
- Added JobManager transition guards, bounded lifecycle event retention, correlation IDs and `/api/v1/jobs/{job_id}/events` SSE. Running cancellation remains truthful and does not claim to terminate blocking provider calls.
- Added process-local `Idempotency-Key` deduplication to evaluation job submission and RAG conversation deletion/document metadata listing.
- Focused verification: `.\.venv\Scripts\python.exe -m pytest tests/test_api.py tests/test_dataset_registry.py tests/test_dataset_storage.py -q` -> `22 passed in 4.15s`; API suite -> `10 passed in 3.27s`; `compileall` passed.
- Existing warnings remain: FastAPI/Starlette TestClient reports httpx2 compatibility and anyio BlockingPortal deprecations. Installed versions: FastAPI 0.141.1, Starlette 1.6.0, httpx 0.28.1, Pydantic 2.13.5, Uvicorn 0.52.4. No dependency change was made.
- Remaining: benchmark/experiment/regression/red-team APIs, native token streaming, API-backed Streamlit mode, and final full deterministic rerun after this slice.

### Final Phase 3 implementation continuation — 2026-12-24
- Added operation job APIs for standard/RAG benchmark, prompt experiment, regression, static/adaptive red-team, RAG evaluation and judge calibration, plus result retrieval.
- Added agent run/trajectory/evaluation retrieval endpoints and generalized idempotency/job submission helpers.
- Added `GenerationStreamEvent`, native Ollama incremental streaming, Groq/OpenRouter SSE parsing, gateway streaming and shared process-local inference concurrency limiting.
- Added Chat and RAG streaming endpoints; completed assistant messages are persisted only after text completion. Added explicit Streamlit Chat API mode through `LLMOPS_EXECUTION_MODE` and `LLMOPS_API_BASE_URL` with visible failures and no fallback.
- Focused result after these changes: `29 passed` across API/gateway/provider tests, `compileall` passed. Full deterministic rerun and final Git review remain required.
### 2026-12-25 Phase 4A PostgreSQL checkpoint

- Starting state verified clean on `master` at `82f5c4264d8e515d4796a6da54f3a073b6428631`.
- Added explicit `file|postgresql` persistence selection, SQLAlchemy 2.0.52 session lifecycle, normalized conversations/messages, RAG metadata/history, datasets/cases and run metadata, repository adapters, Alembic revision `0001_phase4a_storage`, Compose PostgreSQL 16 service, `.env.example`, and safe dataset import utility.
- Chat and RAG streaming mutations now persist through the selected repository; PostgreSQL mode does not fall back to files after failure. Run logging uses the SQL adapter in PostgreSQL mode; vector retrieval, large document bytes, jobs and idempotency remain local/non-durable.
- Environment evidence: Python 3.14.3, Docker 29.8.0, Compose v5.5.1, SQLAlchemy 2.0.52, Alembic 1.20.0, psycopg/psycopg-binary 3.3.11 installed in `.venv`; PostgreSQL 16-alpine healthy on loopback port 5432 with named volume.
- Verification: SQLite Alembic upgrade succeeded; real PostgreSQL `pg_isready` succeeded; `alembic upgrade head` and `alembic current` reported `0001_phase4a_storage (head)`; PostgreSQL repository restart integration `1 passed`; PostgreSQL API suite `12 passed`; focused persistence/API/gateway suite `24 passed, 2 warnings`; final deterministic suite `1079 passed, 7 deselected, 2 warnings in 227.26s`.
- Known limitations: result subsystems other than operational run metadata still use their existing file/MLflow loggers; no durable trace span/event tables or historical Chat/RAG JSONL importer yet; no distributed jobs, Redis, Qdrant or multi-worker guarantees; warnings remain from FastAPI/Starlette TestClient compatibility.
- Next single action: inspect the post-push remote hash and final working-tree status.

### 2026-12-25 Phase 4B persistent vector retrieval checkpoint

- Starting state was verified at Phase 4A commit `4de9e25df042005c66b81d9a6b75d89be26a0cd7`, clean on `master`, with the reported baseline `1079 passed, 7 deselected, 2 warnings`.
- Added explicit `memory|qdrant` vector selection, `QdrantVectorStore`, Qdrant Compose `v1.13.2` with named volume, compatible `qdrant-client>=1.13,<1.14`, and Alembic `0002_phase4b_vector_metadata`.
- PostgreSQL stores normalized `rag_documents` and `rag_document_chunks` metadata, hashes, embedding model/version/dimension and index status. Ingestion is idempotent with compatible vector reuse; replacement/deletion removes stale document-scoped vectors. BM25, RRF and reranking remain reusable service stages.
- Added read-only PostgreSQL/Qdrant reconciliation, exact-versus-HNSW comparison support, Qdrant readiness, API-backed RAG dashboard upload/query integration, and regression tests for metadata, reuse, filtering and deletion.
- Environment evidence: Python 3.14.3, Docker 29.8.0, Compose v5.5.1, PostgreSQL 16-alpine healthy on loopback, Qdrant `v1.13.2` healthy on loopback. Isolated `llmops_phase4b_test` migrated to `0002_phase4b_vector_metadata (head)` without changing the existing `llmops` database or named volumes.
- Real isolated PostgreSQL/Qdrant integration passed `2 passed in 14.35s`; final deterministic suite passed `1082 passed, 9 deselected, 2 warnings in 240.93s`. A repeat with `--durations=10` passed in `231.06s`; the slowest unmarked tests are real local embedding/reranker evaluations (11.22s cross-encoder, 10.14s dense retrieval evaluation, 8.99s semantic chunking, 7.79s hybrid retrieval evaluation) plus MLflow tracker setup (8.14s). The variance and model initialization explain the increase more than the Phase 4B unit tests.
- PostgreSQL/Qdrant-mode Uvicorn startup on port 8014 returned HTTP 200 from `/health/ready` with `storage_ready=true` and `vector_ready=true`; the server was then stopped gracefully. Import/startup is slow in this environment because existing application modules initialize local model-related dependencies.
- Limitations: PostgreSQL and Qdrant have no cross-store atomic commit; reconciliation is read-only; uploaded bytes remain local; jobs/idempotency remain process-local; no sparse Qdrant/BM25 index, vector backup/authentication, multi-worker guarantee or Phase 4C infrastructure was added.

### 2026-12-25 Phase 4C technical-debt entry audit

- Added permanent [TECHNICAL_DEBT.md](./TECHNICAL_DEBT.md) with individually identified dashboard/model, persistence, distributed coordination, durable execution, security/observability, deployment, performance and final-acceptance issues.
- Current dashboard/runtime audit: Chat exposes the three locally installed Ollama models; the Agents page remains a historical evaluation viewer; default agent registration includes calculator and filesystem, Python is opt-in, and Browser is unavailable without an injected search provider.
- Current routing audit: local routes are enabled from the catalog; hosted routes remain gated by API keys and explicit free-eligibility verification. Dynamic discovery, enablement explanations and policy administration remain registered debt.
- Phase 4C entry rule: review `DIST-*` issues before implementation and update their statuses at closure. Phase 4E is explicitly the functional integration and persistence closure phase in `ROADMAP.md`.

### 2026-12-25 Phase 4C distributed coordination checkpoint

- Added explicit `local|redis` coordination selection, Redis 7.4-alpine Compose infrastructure with loopback exposure, health check, AOF and named `llmops-redis-data` volume, plus `redis>=5,<6`.
- Added atomic Redis sorted-set sliding-window rate limiting, owner-safe leased inference permits with renewal/release, shared provider cooldown TTLs, versioned embedding/retrieval cache keys, cache stampede locks, bounded TTLs and document-scoped invalidation. Redis mode fails closed for coordination-critical operations; cache compute-through is separate.
- Integrated coordination through FastAPI dependencies, ModelGateway, cached embeddings, RAG retrieval and readiness. File/local mode remains available. PostgreSQL and Qdrant services/volumes were preserved; no durable jobs or cross-store transaction was introduced.
- Infrastructure evidence: Redis container healthy, `redis-cli ping` returned `PONG`, a synthetic AOF value survived Redis container restart, Redis-mode `/health/ready` returned HTTP 200 with `coordination_ready=true`, and Compose config validated.
- Final test evidence: deterministic suite `1087 passed, 13 deselected, 2 warnings in 88.86s`; combined PostgreSQL/Qdrant/Redis integration `7 passed, 4 deselected in 43.09s`; Redis-only integration `4 passed, 4 deselected in 44.00s`. The combined gate covered PostgreSQL reopen, Qdrant persistence/reconciliation, Redis atomic multi-client behavior, spawned multi-process permits, lease expiry, cache stampede/invalidation and outage handling.
- Phase 4C implementation commit: `68fa3ca`; technical-debt closure evidence commit: `cffe409`; both were pushed to `origin/master` and the final working tree is clean.
- Limitations: `DIST-006` remains `IN_PROGRESS` because controlled PostgreSQL/Qdrant repair is not implemented; jobs/idempotency remain process-local; Redis HA/backups/authentication and performance/load benchmarks remain future work.

### 2026-12-25 Phase 4D durable execution checkpoint

- Starting state verified clean on `master` at Phase 4C `a0b118d361431adc09b39889f88cb9c6e1c2b6dc`; local and `origin/master` matched. PostgreSQL 16, Qdrant 1.13.2 and Redis 7.4 Alpine remained healthy and their named volumes were preserved.
- Added explicit `LLMOPS_JOB_BACKEND=local|postgresql`, Alembic `0003_phase4d_durable_jobs`, PostgreSQL-backed jobs/attempts/events/idempotency/worker heartbeat records, atomic claim with `FOR UPDATE SKIP LOCKED`, owner-token fencing, leases, heartbeats, retries, cancellation, bounded event replay and durable SSE IDs.
- Added allowlisted JSON operation reconstruction for evaluation, benchmark, RAG benchmark/evaluation, judge calibration, prompt experiment, regression, red-team and agent jobs. Added Windows-compatible `python -m app.worker` with configurable concurrency and `--once` mode. Local JobManager behavior remains available.
- Real infrastructure evidence: migration reached `0003_phase4d_durable_jobs (head)` in the isolated Phase 4B PostgreSQL database; durable PostgreSQL tests passed restart persistence and distinct claims (`2 passed in 13.54s`); independent worker execution and forced process termination recovery passed (`1 passed in 62.08s`, later full durable integration `3 passed in 61.46s`).
- Deterministic focused evidence: durable job/API tests `16 passed, 3 deselected, 2 warnings in 15.56s`. Final deterministic suite after Phase 4D changes: `1093 passed, 17 deselected, 2 warnings in 94.86s`. Combined PostgreSQL/Qdrant/Redis/durable integration: `11 passed, 10 deselected, 2 warnings in 118.54s`.
- Limitations: provider-side exactly-once execution is not possible to claim; full per-case checkpoint reuse for every domain runner, complete durable result/trajectory persistence, controlled PostgreSQL/Qdrant repair, dashboard integration and distributed observability remain Phase 4E or later.
- Phase 4D implementation commit: `285149c`; final technical-debt evidence is recorded in the follow-up documentation commit after this checkpoint.

### 2026-12-25 Phase 4E implementation checkpoint

- Starting state: clean `master` at `02977b5edf3bac511a13e24da74e9487a42b4240`, matching `origin/master`; no private data or credentials were staged.
- Implemented model discovery/catalog refresh, failure taxonomy, Alembic `0004`–`0006`, trace/artifact/agent/checkpoint/result repositories, scoped vector repair and explicit Agents API mode.
- Verification: focused discovery/failure/API `21 passed`; trace/artifact/gateway persistence `16 passed`; reconciliation `13 passed`; execution repositories `20 passed, 4 skipped`; dashboard/API `17 passed`; operation results `9 passed`; deterministic `1104 passed, 17 deselected, 2 warnings in 98.59s`; diff check and compileall passed.
- Real read-only evidence: loopback probes succeeded for PostgreSQL 5432, Qdrant 6333, Redis 6379 and Ollama 11434. `/api/tags` returned `qwen3:8b`, `llama3.2:3b`, `qwen3:4b` with metadata. No generation or hosted request was made.
- Remaining risks: hosted eligibility/quota, isolated PostgreSQL migration upgrade and API/worker restart acceptance were not rerun; historical migration, complete dashboard matrix, full checkpoint wiring, provider interruption and GPU inference remain open or blocked.
- Commit/push evidence: implementation checkpoint `a62138e` was pushed to `origin/master` with a clean tree. No secrets or runtime artifacts were included.
- Next single action: perform the authorized isolated PostgreSQL/Qdrant/Redis/worker Phase 4E integration rerun before any Phase 5 work.
## Phase 4E completion audit update — 2026-12-25

The 4E completion audit began at `61f43efb7befa86c7782f719b973ed17d2db978c`.
The latest implementation adds PostgreSQL-safe Alembic revision recording,
benchmark case checkpoint reuse in the durable worker path, authoritative
index-status gating before RAG retrieval, and executable isolated verification
for PostgreSQL, Qdrant and Redis. PostgreSQL upgraded a fresh isolated database
through `0006_phase4e_operation_results`; Qdrant repair and Redis coordination
passed with synthetic namespaced resources; Ollama discovery remained
read-only. Phase 4E is not accepted yet: full runner-by-runner persistence,
historical Chat/RAG importers, complete dashboard verification, streaming
durability and hosted entitlement remain explicitly open or blocked.

### Closure A runner persistence checkpoint — 2026-12-25

- Added forward migration `0007_phase4e_case_results` with normalized
  `operation_result_cases` and unique logical case publication.
- Suitable allowlisted runner paths now receive shared checkpoint context;
  adaptive stateful red-team replay remains explicitly restricted.
- PostgreSQL result publication is owner-fenced and precedes durable job
  completion. Result APIs read aggregate and case records from PostgreSQL.
- Isolated PostgreSQL migration and forced independent-worker recovery passed;
  the recovered benchmark skipped its checkpointed case. Full deterministic
  regression passed `1109 passed, 17 deselected, 2 warnings`.
- Closure A is accepted only for this bounded runner persistence/recovery
  scope. Broader Phase 4E and Phase 5 requirements remain open or blocked.

### Local infrastructure configuration checkpoint — 2026-12-25

- Root cause: the running PostgreSQL container uses the Compose-initialized
  `llmops` role/database and its existing configured development password,
  while application fallback configuration used `llmops_dev`; `.env` had no
  database URL and the current shell had no `LLMOPS_DATABASE_URL` override.
- The ignored `.env` now contains the local full-infrastructure profile. No
  password, hosted key or database volume was reset or committed.
- The normal `llmops` database was at `0002_phase4b_vector_metadata`; setup
  upgraded it to `0007_phase4e_case_results`.
- Added Windows scripts for setup, idempotent start, status and safe stop.
  Actual startup reached API readiness, worker heartbeat readiness and
  Streamlit availability. A synthetic durable job completed successfully.
- Docker memory snapshot: PostgreSQL 217.2 MiB, Qdrant 222.5 MiB, Redis
  5.2 MiB; existing Graph RAG Neo4j containers were 767.2 MiB, 781.6 MiB and
  651.6 MiB respectively. No Graph RAG container was modified.

### Hosted provider free-tier verification — 2026-12-25

- Repository checkpoint verified at `fd744b4db466dbe9777e13cfda5b3a5bdd47c313`.
- Groq authentication succeeded against the official models endpoint and
  returned 11 current model records. No Groq inference was sent: the endpoint
  did not provide account-specific free-plan/quota evidence, so Groq remains
  disabled by `GROQ_FREE_ELIGIBILITY_VERIFIED=false`.
- OpenRouter authentication succeeded. The account endpoint reported
  `is_free_tier=true` and `free_model_daily_requests={used:0, limit:50,
  remaining:50}`. The current catalog returned 458 models, 14 `:free`
  variants and 18 zero-priced models. The local ignored profile enables only
  `openrouter/free`; paid fallback remains disabled.
- OpenRouter live ModelGateway generation returned `102` for the deterministic
  arithmetic prompt with 31 prompt, 51 completion and 82 total tokens in
  2206.01 ms. A current `liquid/lfm-3-1.7b:free` native gateway stream
  returned visible `102` text in 1266.57 ms to first text and 1271.8 ms total,
  with 24 prompt, 52 completion and 76 total tokens.
- FastAPI chat generation returned `102` with run and trace references.
  PostgreSQL contains the hosted run/trace records and Redis coordination was
  active. API SSE emitted native started/reasoning/completed/usage events; one
  router response exhausted its small reasoning cap without visible text.
- Automatic routing selected only the enabled OpenRouter free route when the
  provider was preferred. Groq and all paid/unverified hosted routes remained
  disabled with `free_eligibility_not_verified`.

### 2026-12-25 Phase 4E Closure B completion

- Added provider answer-contract coverage for reasoning-only budget exhaustion:
  provider completion, finish reason, usage/reasoning-token usage and resolved
  model identity are preserved separately from visible answer success. Chat and
  RAG never persist an empty assistant answer.
- Added historical source audit/import coverage in
  `scripts/migrate_file_storage.py`; all 17 current data sources were valid and
  classified, with typed Chat/RAG/dataset import and controlled artifact
  references for legacy result families.
- Verification: final deterministic suite `1117 passed, 17 deselected, 2
  warnings in 106.49s`; focused post-fix provider/Chat/Closure suite `25
  passed, 2 warnings`; compileall passed.
- Live evidence: three authorized OpenRouter free requests, including native
  streaming. The first exposed the null-content adapter gap; two post-fix
  reasoning-only responses had `finish_reason=length`, bounded
  completion/reasoning usage and resolved free-model identities. No paid or
  Groq request was made and no empty answer was published.
- Next single action: commit and push the verified Closure B changes, then
  stop before Closure C or Phase 5.

## 2026-12-26 Phase 4E Closures C-F checkpoint

- Changed implementation: durable agent restoration/checkpoint callbacks and
  owner fencing in `app/agent/runtime.py`, `app/api/operation_registry.py`,
  `app/worker.py`, `app/persistence/execution_repositories.py`; PostgreSQL row
  locks in `app/persistence/repositories.py`; artifact metadata/reconciliation
  in `app/persistence/artifacts.py`; shared API dashboard operations in
  `app/dashboard/api_client.py` and explicit API-mode propagation in Chat/RAG.
- Tests: focused agent/persistence/vector suite `23 passed in 4.54s`; dashboard
  data suite `13 passed in 1.84s`; full deterministic suite `1121 passed, 17
  deselected, 2 warnings in 109.69s`; compileall and `git diff --check` passed.
- Infrastructure: `scripts/start.ps1 -SkipMigrations` started API, independent
  worker and Streamlit; status confirmed PostgreSQL authentication, Alembic
  `0007_phase4e_case_results`, Qdrant, Redis, API readiness and worker
  readiness. No hosted request was made in this batch.
- Remaining limitations: no new browser interaction evidence; Groq free
  entitlement and Ollama GPU remain external blockers; cross-store writes are
  not transactional; ambiguous agent side effects are not auto-replayed.
- Agent restart evidence: isolated PostgreSQL verifier passed worker crash,
  lease recovery, compatible checkpoint restore, one calculator execution and
  historical trajectory publication.
- Next single action: commit the verified Closure C-F implementation and
  documentation, push normally, then verify local/remote HEAD and working tree.

## Phase 5/6 batch checkpoint — 2026-12-26
- Implemented migration `0008_phase5_identity` for tenants, users, memberships, scrypt hashes, JWT revocation, hashed API keys and audit events.
- Added protected Chat tenant ownership, fail-closed foreign/unowned access, secure headers, CORS allowlist, request-size guard, bounded metrics, optional OTel, SSRF validation and high-risk tool denial.
- Added non-root Docker images, isolated Compose deployment, CI workflow, Prometheus/Grafana configuration, PostgreSQL/Qdrant backup helpers and DR runbook.
- Focused evidence: 19 security/API/tool tests passed in 16.23s with 2 existing warnings; fresh and repeat SQLite Alembic upgrades reached `0008_phase5_identity (head)`.
- Limitations: full repository-wide tenant audit, real container startup, real restore, hosted CI and isolated Python sandbox remain unverified. Python/browser execution remains disabled.

## Phase 5/6 continuation — 2026-12-26
- Added fail-closed tenant checks to RAG conversations/documents/messages,
  local/durable job reads/events/cancellation, agent trajectory reads,
  observability reads and operation-result reads. Durable operation submissions
  carry the trusted tenant; `0009_phase5_resource_ownership` adds result ownership.
- Added `PHASE5_6_ACCEPTANCE.md`, checksum/version/config backup metadata,
  guarded PostgreSQL restore, Qdrant artifact verification and Grafana
  provisioning files.
- Verification: two-tenant SQLite Chat/RAG/job denial plus security/tool/result
  focus passed `17 passed, 2 warnings in 24.25s`; auth passed `4 passed, 2
  warnings in 17.13s`; Alembic reached `0009_phase5_resource_ownership (head)`;
  compileall and diff check passed.
- The initial Docker-engine blocker was superseded by actual isolated image,
  Compose, PostgreSQL/Qdrant/Redis, backup/restore and Streamlit verification.

## Phase 5/6 final continuation evidence — 2026-12-26
- Docker images built and isolated Compose startup passed for API, worker,
  Streamlit, PostgreSQL, Qdrant and Redis. API/dashboard were loopback-only;
  readiness and authenticated bootstrap passed; Alembic reached `0009`.
- Synthetic PostgreSQL dump/restore, Qdrant snapshot/recovery, Redis restart
  recovery and authenticated bounded API metrics passed. Prometheus/Grafana
  readiness passed, but Prometheus scraping remains open because the API
  metrics endpoint requires credentials and the static profile has no safe
  credential injection.
- CI run `51986292513` passed in 2m56s; Compose config passed in 8s. Local
  final deterministic suite remains `1128 passed, 17 deselected, 2 warnings`.
- Acceptance remains conditional: repository-wide tenant propagation,
  credentialed Prometheus scrape, isolated Python execution and browser/search
  transport are not complete.
