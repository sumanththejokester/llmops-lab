# ARCHITECTURE.md — LLMOps Lab

## Executive intent
A local-first AI operations control plane that makes LLM behavior selectable, measurable, testable and inspectable. It separates model access, application capabilities, and quality/operations. This is a working engineering lab, not a claim of enterprise production readiness. The uploaded repository snapshot is the implementation baseline; STATE records verification and gaps.

```mermaid
flowchart TD
 UI[Streamlit operations console] --> C[Chat service]
 UI --> R[RAG Chat service]
 UI --> D[Operations reports]
 C --> A[Agent runtime]
 C --> G[ModelGateway]
 R --> P[RAG pipeline]
 P --> G
 A --> G
 A --> T[Tool registry / safety / executor]
 E[Evaluation / regression / benchmark / experiments] --> G
 S[Red team / defense / adaptive loop] --> G
 G --> MR[Optional model router]
 MR --> REG[Model registry and policies]
 G --> L[Provider rate limiters]
 L --> O[Ollama adapter]
 L --> OR[OpenRouter adapter]
 L --> GR[Groq adapter]
 G --> OBS[Run / trace / span / event]
 OBS --> J[JSONL run log]
 E --> TR[Local / MLflow tracking]
 J --> D
 TR --> D
 S --> D
```

## Phase 4D durable execution

```mermaid
flowchart LR
  API[FastAPI] -->|validated JSON| J[DurableJobManager]
  J --> PG[(PostgreSQL jobs / attempts / events / idempotency)]
  W1[Worker process 1] -->|SKIP LOCKED claim| PG
  W2[Worker process 2] -->|SKIP LOCKED claim| PG
  W1 --> REG[Allowlisted operation registry]
  W2 --> REG
  REG --> SERVICES[Existing evaluation, benchmark, agent and gateway services]
  SERVICES --> REDIS[(Redis coordination)]
  J --> SSE[Durable event replay / SSE]
```

`LLMOPS_JOB_BACKEND=local|postgresql` selects the execution backend. Local
mode continues to use the bounded in-process `JobManager`. PostgreSQL mode
stores a bounded JSON request payload, status, attempts, owner token, ownership
generation, lease, cancellation timestamp, progress, result and error
classification in normalized tables. `job_events` is the durable replay
source; SSE connections poll it and do not hold a transaction open.

The state machine is `queued -> running -> succeeded|failed|cancelled`, with
`running -> retry_waiting -> running` for bounded retryable failures and
`running -> recovery_required` after exhausted lease recovery. Cancellation is
a persistent request and is confirmed only at a safe worker boundary. A claim
is committed before execution. Completion, progress, renewal and failure are
conditional on `(job_id, worker_id, ownership_token, ownership_generation)`;
this fences stale workers at the database boundary. It cannot fence an
already-issued external provider request, so exactly-once provider execution
is not claimed.

The worker uses a stable process identity, heartbeat row, configurable polling
and concurrency, lease renewal and graceful shutdown. It reconstructs only
allowlisted operations from versioned JSON payloads. A worker crash leaves an
expired lease; a later worker marks it retryable or `recovery_required`
according to attempt policy. Retry backoff is bounded exponential delay with
jitter and operation failures are classified before retry. Existing Redis
coordination remains active through `ModelGateway`; durable jobs do not create
per-worker quota allowances.

Arrows describe conceptual dependencies; not all tracking outputs have a dedicated UI. No separate production REST service is established in the inspected snapshot.

## Repository map
| Path | Responsibility |
|---|---|
| `app/core` | Settings, rate limiter, IDs, run logger, trace/span/event contracts |
| `app/models` | Provider ABC, adapters, gateway/factory, result, registry, router/policies |
| `app/chat` | Conversation and message contracts, chat orchestration |
| `app/rag` | Loaders, chunking, embeddings, vector store, retrieval, reranking, context, citations, prompts, generation, service |
| `app/rag_chat` | Document attachment, conversation history, RAG question flow |
| `app/evaluation` | Deterministic/semantic metrics, judge, calibration, aggregation, agent trajectory metrics |
| `app/rag_evaluation` | Retrieval/generation evaluation, unified runs |
| `app/rag_benchmark` | Shared RAG pipeline, dataset, per-model evaluation, reports |
| `app/benchmark`, `app/experiments` | Model comparisons and prompt experiments |
| `app/agent` | Planner/parser/runtime, registry, executor, safety, tools |
| `app/redteam` | Attacks, runner, defense, judge, adaptive feedback and reports |
| `app/regression` | Baseline, quality gates, runner, CLI, CI helpers |
| `app/datasets` | Dataset models, registry, serialization/storage |
| `app/tracking` | Experiment tracker interface, local JSONL and MLflow adapters |
| `app/dashboard` | Streamlit pages and data adapters; main.py entry point |
| `tests`, `examples`, `scripts` | Verification and runnable demonstrations |

## Model access contracts
`ModelProvider.generate(prompt, model, **kwargs) -> GenerationResult` is the adapter interface. `GenerationResult` contains text, requested model, provider, latency, optional actual model, finish reason, token counts, and provider metadata; unavailable values remain `None`. Common aliases are normalized before adapter-specific mapping. Hosted adapters reject unsupported options rather than forwarding Ollama-only fields. Typed configuration, authentication, rate-limit, timeout, network, and malformed-response errors are logged as failed gateway runs.

`ModelRoute(model, provider, priority, enabled, metadata)` is registered by `(provider, model)`. `ModelCatalog` is the authoritative configured catalog and produces the dashboard registry; it records credential requirements, execution mode, free-eligibility provenance, verification state, and capabilities. `RoutingRequest` includes task_type, preferred model/provider, min_quality and max_latency_ms. `ModelRouter` chooses preferred-model or constraint policy; returns `RoutingDecision` with reason and metadata. Registry/router do not invoke providers. Quality and latency profiles remain illustrative until compatible benchmark evidence exists. Routing is rule-based, not a learned classifier.

Rate limiter uses a monotonic clock, lock-protected deque, bounded acquisition, and shared process-local instances for equivalent configured windows. OpenRouter has separate minute/day windows. Gateway retries only typed transient failures with bounded exponential delay and optional `Retry-After`; permanent configuration/authentication errors are not retried. This is not distributed quota enforcement.

## Chat and RAG flows
Normal Chat: UI -> ChatService -> conversation history/prompt -> optional routing -> gateway -> adapter -> GenerationResult -> assistant message. Agent mode branches into AgentRuntime. Plain chat state is held in service memory; UI persistence behavior should be verified separately. RAG Chat persists history JSON and uploaded documents under `data/rag_chats`, then invokes RAG service with document and history.

```mermaid
flowchart LR
 F[TXT / MD / PDF / DOCX] --> DL[Document loader]
 DL --> CH[Fixed / recursive / semantic chunking]
 CH --> EM[BGE embeddings]
 EM --> VS[In-memory vector store]
 CH --> BM[BM25 corpus]
 Q[Query] --> DE[Dense retrieval]
 VS --> DE
 Q --> BM
 DE --> HF[RRF hybrid fusion]
 BM --> HF
 HF --> CE[CrossEncoder reranking]
 CE --> CB[Context budget]
 CB --> PB[Prompt + citations]
 PB --> G[ModelGateway]
 G --> AN[Answer]
```

Document/chunk IDs and metadata preserve source/page provenance. Default chunking is recursive, 500 characters, overlap 50; semantic threshold .75 and minimum size 100. Embedding model BAAI/bge-small-en-v1.5; reranker cross-encoder/ms-marco-MiniLM-L-6-v2. Dense cosine search and BM25 scan the in-memory corpus; RRF uses k=60. Reranker jointly scores query/chunk pairs. Context builder bounds text and estimated tokens; citation builder records evidence; prompt builder separates instructions/history/context. Citations are provenance, not verification. RAG Chat reloads attached documents for questions; inspect caching/index lifecycle before claiming persistent indexes. RAG benchmark shares retrieval infrastructure and varies generation target, with separately configurable judge.

## Agent execution
```mermaid
flowchart TD
 U[Task] --> PL[Planner + tool schemas]
 PL --> G[Gateway / LLM]
 G --> PA[Response parser]
 PA -->|FINAL| F[AgentResult]
 PA -->|TOOL_CALL| SA[Safety and registry]
 SA --> EX[Executor]
 EX --> TO[Calculator / Python / filesystem]
 TO --> OB[Observation + trajectory]
 OB --> PL
 PA -->|invalid| ER[Explicit failure]
```

Planner sends tool descriptions and schemas; parser interprets text protocol; executor checks permissions and tool availability, invokes tool and captures errors. State stores steps and messages; runtime bounds steps/tool calls. Defaults 10 steps, 10 calls, 120s configured timeout, 10000-character configured tool output limit. Enforcement is incomplete; see STATE. Calculator uses AST allowlist; Python restricted exec is not a sandbox; filesystem resolves paths within workspace; browser requires injected search function and is not registered in app factory. Agent evaluation uses expected output/tool sequence/steps and judge of task success/tool use/trajectory/final quality. Current agent trace linkage is incomplete. Native structured tool calls and strict fallback parser are planned.

## Quality and security
General evaluation: input/reference/output -> deterministic metrics, embedding similarity, LLM judge -> metric results -> aggregation/report. Judge calibration compares expected and actual scores. RAG evaluation separately scores retrieval (precision/recall/RR) and generation (relevance, faithfulness, correctness); unified runner combines records. Benchmarks fix dataset and evaluator while varying provider/model; experiments vary prompt. Dataset versions and hashes identify inputs. Regression compares current evaluation to baseline and applies overall/per-metric thresholds and allowed drops; CLI/CI helpers exist, hosted CI deployment not established.

Red team: registry -> attack -> optional defense pipeline -> target model -> heuristic or judge -> report -> adaptive feedback/generator -> next iteration. Defense and model resistance must be reported separately; distinguish blocked, reached, resisted, successful and errored. Regex PromptGuard is a fast first layer, not complete protection. Use only authorized test environments and synthetic data. Adaptive attacks and judge reliability require bounded iterations and calibration.

## Observability and persistence
RunRecord captures generation status, IDs, latency, tokens, input/output and errors. Trace contains spans (duration-bearing operations) and events (point-in-time records). Current gateway tracing is mainly per model call, not full distributed end-to-end tracing. Run log `data/runs/runs.jsonl`. Local tracker appends snapshots and reloads latest by experiment ID. MLflow adapter logs params, metrics and artifacts; its in-memory record index is not a full durable query API. SQLite `mlflow.db` exists in snapshot; do not conflate it with a dedicated application database. Dashboard displays historical data, not live production SLOs. Sensitive prompt/output logs need redaction, retention and access controls before deployment.

## Decisions and alternatives
| Decision | Why | Trade-off / next evolution |
|---|---|---|
| Local-first Ollama | Low cost, privacy/control, easy iteration | Hardware limits; verified free hosted adapters |
| Gateway + adapters | Reuse, governance, portability | Central coupling; normalize capabilities and errors |
| Hybrid retrieval + reranking | Lexical and semantic complementarity | More latency/compute; benchmark ablations |
| In-memory vector store | Minimal infrastructure, testable | O(Nd), volatile; persistent ANN index later |
| Multiple evaluation modes | No single metric is reliable | Judge cost/bias; calibration and human labels |
| Streamlit | Rapid Python-native UI | Limited multi-user/custom UI; API/frontend later if needed |
| JSONL + MLflow | Simple local logging + experiment ecosystem | Concurrency/query limits; durable stores later |
| Custom agent runtime | Explicit control and educational visibility | Protocol brittleness; native structured tools and isolation |

## Target production boundary (planned)
Authenticated API, shared provider quotas, retry/circuit breaker, durable job queues, persistent vector and metadata stores, isolated tools, redacted telemetry with correlated spans, CI quality gates, versioned datasets/model profiles, Docker/reproducible environments. None of these should be claimed complete solely because a dependency or config field exists.

## Phase 2B amendments
- Agent runs now receive a run ID and trace ID; planner generations receive parent IDs and gateway trace events record the relationship. Tool timeouts return an explicit non-cancellation diagnostic because Python threads cannot be safely killed in-process.
- The default agent factory registers calculator and filesystem only. Python is a trusted-local opt-in (enable_python=True) and remains explicitly non-sandboxed; hosted agents must not enable it.
- Red-team reports distinguish defense-blocked, completed, provider-error and judge-inconclusive outcomes. Attack, reach, resistance and failure denominators are calculated from their relevant statuses rather than treating failures as security successes.
- Benchmark results include dataset hashes and per-case status. Compatible benchmark evidence can create PerformanceProfile records keyed by (provider, model, dataset, evaluation signature) and overlay measured metadata into a catalog copy. Incompatible evidence is rejected and absent measurements remain unknown.
- Hosted catalog routes require a credential plus an explicit operator free-eligibility flag. This is a safety gate, not proof of account entitlement. scripts/provider_smoke.py is a separate, one-request, explicitly authorized verification path.
- The real local Ollama smoke remains outside the application defect boundary: the current Windows/GTX 1650 environment reproduces llama-server termination with CUDA shared-object initialization failure. No driver or system change was made.

## Phase 2 closure boundary
Software-level Phase 2 acceptance is complete for the deterministic and mocked scope. The runtime boundary is explicit: the Ollama HTTP service is healthy, a process-local CPU-only Ollama server can load and execute qwen3:4b, while the normal GPU path fails in llama-server during CUDA shared-object initialization. Hosted provider calls remain opt-in and manually entitlement-gated. Production API concerns such as authentication, durable queues, shared quotas, and distributed tracing belong to Phase 3 and were not introduced here.

## Phase 3 API architecture

The FastAPI application is a transport layer over the existing application
services. It does not instantiate provider clients in route handlers and does
not implement model, retrieval, evaluation, or agent business logic itself.

~~~mermaid
flowchart TD
  C[REST client] --> M[Correlation middleware]
  M --> R[Versioned API routes]
  R --> S[Existing application services]
  S --> G[ModelGateway]
  G --> P[Provider adapters]
  R --> O[Run/trace loaders]
  O --> L[JSONL and tracking artifacts]
  R --> J[Process-local bounded JobManager]
~~~

ApplicationContainer owns one catalog, router, gateway, ChatService and
agent runtime per process. Conversation mutation is protected by a
process-local lock. The container is injected into routes and can be replaced
in tests with deterministic fakes. Uvicorn workers do not share this state.

Current API groups include health/readiness, model catalog, routing decisions,
Chat lifecycle/messages, RAG conversation/document lifecycle and generation,
agent runs/tools, deterministic evaluations, bounded job status/cancellation,
and paginated runs/traces/metrics. API errors use a stable error object with
code, message, details and request_id. Request IDs are accepted or generated
by middleware and returned in X-Request-ID.

The job manager uses a bounded process-local ThreadPoolExecutor. Jobs are
queued/running/succeeded/failed/cancelled and are not durable across restarts.
Cancellation is only reported when a queued future is actually cancelled;
already-running synchronous work is not falsely reported as cancelled.

The API binds to loopback by default when started with Uvicorn. It has request
validation, bounded upload size/type/signature checks, server-side agent tool policy, no public
Python tool, no arbitrary tool registration, no credential mutation, and no
permissive authenticated CORS configuration. It is not yet suitable for
unrestricted public deployment: authentication, durable jobs, distributed
quotas, persistent metadata and multi-tenancy are future production work.

### Phase 3B reliability additions

Dataset routes expose versioned, hash-addressed datasets with validated
identifiers, metadata, case counts and explicit contents. Job submissions use
a bounded process-local executor and a guarded lifecycle:
`queued -> running -> succeeded|failed|cancelled`.

```mermaid
stateDiagram-v2
  [*] --> queued
  queued --> running
  queued --> cancelled: queued future cancelled
  running --> succeeded
  running --> failed
  running --> cancelled: cooperative cancellation only
```

Job lifecycle events are retained in a bounded in-memory window and exposed as
SSE at `/api/v1/jobs/{job_id}/events`. They are not durable replay. Evaluation
job submissions accept `Idempotency-Key`; equivalent requests reuse a process-
local job during retention, conflicting payloads return 409, and this is not
exactly-once execution across restarts or workers. Native provider token
streaming is not claimed: the gateway/provider contract remains synchronous
and the API does not simulate deltas by splitting completed text.

The provider contract now also has an optional `stream()` path returning
`GenerationStreamEvent` values. Ollama uses its incremental chat iterator;
Groq and OpenRouter parse OpenAI-compatible SSE data lines. `ModelGateway`
applies provider selection, free-model checks, rate limiting and a shared
process-local inference semaphore. Chat and RAG stream endpoints emit
retrieval/delta/completion/error events and commit assistant messages only
after successful text completion. API-backed Streamlit Chat is selected only
by `LLMOPS_EXECUTION_MODE=api`; failures are surfaced without embedded retry.
## Phase 4A persistence

Persistence is selected explicitly with `LLMOPS_PERSISTENCE_BACKEND=file|postgresql`. File mode preserves existing JSON/JSONL and in-memory adapters. PostgreSQL mode creates one SQLAlchemy 2.x engine during startup and uses a short-lived session per repository operation. Failed required database checks make readiness unavailable; there is no silent file fallback.

The initial Alembic schema normalizes conversations/messages, RAG metadata/messages, datasets/cases, and operational run metadata. Frequently queried provider/model, status, trace, timestamp, dataset identity and message ordering fields are relational/indexed; flexible metadata and citations use JSON/JSONB. Uploaded document bytes remain local files and vector indexes remain in-memory. Process-local jobs and idempotency remain non-durable.

```mermaid
erDiagram
  conversations ||--o{ messages : contains
  rag_conversations ||--o{ rag_messages : contains
  datasets ||--o{ dataset_cases : contains
  conversations { string conversation_id PK; string provider; string model }
  messages { string message_id PK; string conversation_id FK; int sequence }
  datasets { int dataset_id PK; string name; string version; string sha256 }
  dataset_cases { int case_id PK; int dataset_id FK; int sequence }
  runs { string run_id PK; string trace_id; string status; string actual_model }
```

Use `docker compose -f docker-compose.postgres.yml up -d`, then `alembic upgrade head`. Stop without deleting data with `docker compose -f docker-compose.postgres.yml stop`. Preview supported dataset imports with `python scripts/migrate_file_storage.py`; add `--execute` only after reviewing counts. Historical chat/RAG imports are not silently performed.

## Phase 4B persistent vector retrieval

PostgreSQL remains the system of record for normalized RAG document and chunk
metadata; Qdrant is the derived persistent vector index. `VectorStore` remains
backend-neutral: memory is the default and `QdrantVectorStore` is selected with
`LLMOPS_VECTOR_BACKEND=qdrant`. PostgreSQL stores content/chunk hashes,
embedding model/version/dimension, ordering and index status. Qdrant stores
vectors and filterable document/chunk payloads. Uploaded bytes remain local.

Ingestion is idempotent for matching content, chunking and embedding
configuration. Compatible unchanged embeddings are reused; replacements and
deletions remove stale document-scoped vectors. Dense retrieval uses Qdrant
HNSW by default and exposes exact-search comparison; BM25, reciprocal-rank
fusion and reranking remain service-level stages. A read-only reconciler reports
PostgreSQL/Qdrant missing or orphaned chunk IDs. Readiness requires Qdrant in
Qdrant mode, with no silent fallback. Cross-store atomic commits, distributed
workers, backups/authentication and vector migrations remain future work.

## Phase 4C distributed coordination and caching

Coordination is explicit through `LLMOPS_COORDINATION_BACKEND=local|redis`.
Local mode preserves process-local behavior. Redis mode uses loopback
`redis:7.4-alpine` and namespaced keys. The gateway uses an atomic sorted-set
sliding-window limiter, owner-token leased inference permits and shared
provider cooldown TTLs. Lua scripts make admission and owner-safe
release/renewal one Redis operation. Redis mode fails closed for quota,
concurrency and cooldown operations; cache compute-through is independent.

Embedding and retrieval caches use bounded TTLs and compatibility-aware keys.
Embedding keys include content SHA-256, model, version and dimension.
Retrieval keys include document/version, query digest and retrieval
configuration. `CacheCoordinator` uses owner-token locks with bounded wait to
prevent stampedes; document replacement/deletion invalidates document-scoped
retrieval keys. PostgreSQL remains metadata authority and Qdrant remains the
derived vector index, so invalidation is not an atomic cross-store commit.
Readiness reports Redis separately in Redis mode. Redis AOF and its named
volume preserve state across container restart. Jobs and idempotency are
process-local in local mode and PostgreSQL-backed when Phase 4D durable mode is
selected.

```mermaid
flowchart LR
  API[FastAPI / Streamlit] --> COORD[CoordinationBackend]
  COORD --> LOCAL[Local process backend]
  COORD --> REDIS[(Redis 7.4 AOF)]
  GW[ModelGateway] --> RL[Sliding-window limits]
  GW --> SEM[Leased inference permits]
  GW --> CD[Provider cooldown]
  RAG[RAGService] --> EC[Embedding cache]
  RAG --> RC[Retrieval cache + stampede lock]
  RAG --> PG[(PostgreSQL metadata)]
  RAG --> Q[(Qdrant vectors)]
```

## Phase 4E integration foundations

`OllamaDiscovery` performs bounded, cached `/api/tags` and optional `/api/ps`
reads. `ModelCatalog` merges metadata with explicit policy using
`(provider, model)` identity; discovered models are visible but not silently
enabled. Hosted routes remain gated by credentials and explicit free
eligibility verification.

PostgreSQL owns durable trace/span/event, agent execution/step,
case-checkpoint and normalized operation-result records through revisions
`0004`–`0006`. MLflow remains a tracking projection. New trace writes redact
prompt/content/credential keys. Local artifacts use hashes, size/type checks,
resolved-root validation and atomic publication.

Vector repair is explicit and scoped: dry-run first, exact document
confirmation, bounded records, PostgreSQL-authoritative missing-vector
rebuild, scoped stale deletion and cache invalidation. Replacement metadata
is `indexing` until vector publication finishes; cross-store atomicity is not
claimed.
## Phase 4E consistency additions

PostgreSQL remains authoritative for document generation state. The persistent
indexer publishes `indexing` metadata before vector work and `ready` only after
the vector generation is complete; RAG retrieval checks this state before
using Qdrant results. `VectorReconciler` repairs only an explicitly confirmed
document scope, with bounded missing-vector rebuilds and stale-vector removal,
then invalidates document-scoped retrieval cache entries.

Durable benchmark execution now passes a `SqlCaseCheckpointRepository` through
the allowlisted operation registry. Each case fingerprint includes dataset
identity/hash, model/provider, generation configuration and threshold. A
compatible completed case is reused; incompatible cases are recomputed. This
is per-case recovery, not arbitrary provider-call continuation.

### Closure A operation result publication

Durable operations publish one deterministic `operation_results` row per
`(job_id, operation_type)` and normalized `operation_result_cases` rows per
logical case. Case rows retain provider/model roles, attempt, run/trace
references, metrics, failure classification and bounded result JSON. The
unique `(result_id, case_id)` constraint makes replayed publication idempotent.
The checkpoint repository fingerprints a canonical identity containing job,
operation, dataset/configuration and model roles; a cached case is reused only
when the fingerprint matches.

Workers claim and renew a PostgreSQL lease, execute outside a transaction, then
fence result/trajectory writes by worker ID, ownership token and generation.
Domain persistence precedes job completion. A crash after a case checkpoint
commits leaves the job recoverable; the next attempt reuses that case and
executes only compatible missing cases. This is database publication fencing,
not exactly-once external provider execution. Adaptive red-team loops do not
claim arbitrary mid-loop recovery because their complete mutable state and
side effects cannot be reconstructed safely.

## Phase 4E Closure C-F additions

Durable agents use the existing job ownership lease and case checkpoint tables.
Each committed step stores a bounded observable snapshot and a configuration
fingerprint. A compatible retry restores state at a safe boundary and
preserves execution/trace identity; stale ownership cannot publish a checkpoint
or terminal trajectory. External side effects remain at-least-once or operator
recovery boundaries, never an unqualified exactly-once claim.

The dashboard has shared API-mode adapters for catalog, routing, runs, jobs and
agent trajectories. API mode is explicit and errors are surfaced; embedded mode
remains a separate local workflow. PostgreSQL conversation writes lock the
conversation row before replacing ordered messages. Artifact publication is
filesystem-atomic, metadata is authoritative for ownership/hash/size/type, and
reconciliation reports missing or untracked files without deleting them.

## Phase 5/6 security and deployment

Protected API mode uses PostgreSQL identity records and centralized dependencies. A principal carries user, tenant, role and bounded permissions. New Chat resources carry tenant metadata; protected reads reject missing or mismatched ownership rather than guessing legacy ownership. JWTs are short-lived and revocable; API keys are stored only as hashes. Audit records are operational evidence, not tamper-proof logs.

Optional OpenTelemetry spans and bounded Prometheus metrics complement authoritative application traces without recording prompts, chain-of-thought or raw tool output. Deployment uses non-root images and an isolated Compose project with private backend networking and named volumes. PostgreSQL/Qdrant backups are explicit target-scoped operations; Redis leases are intentionally not restored.

The 2026-12-26 continuation adds trusted tenant propagation for RAG objects,
jobs and operation results, with fail-closed reads for legacy unowned records.
Derived-store producers still need complete tenant propagation and real
multi-service proof; see `PHASE5_6_ACCEPTANCE.md`.
