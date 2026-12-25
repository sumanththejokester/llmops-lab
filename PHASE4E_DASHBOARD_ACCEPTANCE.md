# Phase 4E dashboard acceptance matrix

Evidence date: 2026-12-26. API-mode verification uses the existing FastAPI
transport and shared dashboard clients. No browser interaction is claimed in
this batch; Streamlit availability was verified by the startup/status scripts.

| Page/workspace | API support | Embedded support | Durable/history | Progress/cancel | Current evidence | Limitation |
|---|---|---|---|---|---|---|
| Chat | Shared `ApiChatService`; persistent conversation/message routes | Existing service | PostgreSQL conversation history and run/trace links | Native streaming contract; cancellation is provider-dependent | Existing Closure B tests; full deterministic suite | No new browser run |
| RAG Chat | Shared `ApiRAGChatService`; upload/history/message routes | Existing service | PostgreSQL history; Qdrant reconciliation primitives | Streaming/error states | Existing RAG/API tests; full deterministic suite | Complete index replacement remains eventual consistency |
| Runs/Traces | `/api/v1/runs`, trace retrieval | File-backed embedded data | PostgreSQL when configured | Job events available separately | API client and startup readiness | No browser run |
| Agents | Tools, synchronous run, durable job, history and trajectory clients | Existing runtime | Agent trajectory and bounded checkpoints | Cooperative cancellation; automatic safe retry | Runtime/repository tests; full suite | Ambiguous side effects are not replayed |
| Evaluations | Existing evaluation and calibration job routes | Existing local runners | Durable operation results | Job manager events/cancel | Operation registry and full suite | Page still needs broader case-level UI work |
| Benchmarks | Existing benchmark/RAG benchmark routes | Existing runners | Durable operation results/checkpoints | Job events/cancel | Closure A runner evidence and full suite | No synthetic values are manufactured |
| Experiments/Regression | Existing job routes and result ownership | Existing runners | PostgreSQL result ownership | Job events/cancel | Operation registry tests and full suite | No new browser run |
| Red Team | Static/adaptive job routes | Existing runners | Durable operation results | Bounded adaptive execution/cancel | Existing deterministic tests and full suite | No unsupported mid-loop recovery claim |
| Routing/Models | Shared model catalog, refresh and routing decision clients | Catalog-backed embedded route | Decision metadata | N/A | API readiness, model/routing tests | Hosted routes remain free-eligibility gated |
| Operations | Jobs, attempts, results, runs and readiness APIs | Existing local status data | PostgreSQL jobs/results/traces | Progress, cancellation, ownership fencing | Full startup/status evidence | Redis safety depends on configured fail-closed mode |

The matrix distinguishes deterministic tests from real infrastructure evidence;
it does not convert mocked UI checks into browser acceptance.
