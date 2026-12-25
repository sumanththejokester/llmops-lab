# AGENTS.md — LLMOps Lab

## Mission and context loading
Build a local-first, provider-neutral LLM operations platform, not just a chatbot. Owner: Sumanth Badugu. Read `STATE.md` first for the active checkpoint, then the relevant section of `ARCHITECTURE.md`. Consult `ROADMAP.md` for scope and `LEARNING.md` only when theory or interview preparation is requested. The actual working tree and test output take precedence over these historical documents. Do not load every file or entire logs unnecessarily.

At the beginning of every phase, inspect `TECHNICAL_DEBT.md` for unresolved
issues assigned to that phase. At the end of every phase, update the register
using actual implementation and verification evidence. Every incomplete feature,
deferred milestone, known bug, integration gap, security restriction, external
blocker and unverified capability must have a unique issue ID, current and
expected behavior, root cause when known, priority, target phase, dependencies,
acceptance criteria, required verification, status and closure evidence. Do not
silently defer issues; deferrals require a reason and a new target phase. Do not
mark issues resolved merely because documentation or mocked tests exist.

## Collaboration contract
- Default to hands-on implementation, one small concrete action at a time. In interactive guidance, give one PowerShell command or one precise file edit, then wait for output. Avoid repeated inspection of files already available to you.
- In Codex, inspect the local repository directly; do not ask the owner to paste files you can read. Keep changes narrowly scoped to the agreed step; report changed paths, rationale, tests and blockers. Do not commit, push, install dependencies, or use paid services without authorization.
- The owner understands GenAI fundamentals; avoid unsolicited lectures. Explain design choices and trade-offs when asked. Maintain the learning notes as a separate reference.
- Before editing, inspect `git status --short` and relevant diffs; preserve existing user changes. Never reset or overwrite unrelated work. After a meaningful checkpoint, update STATE and ROADMAP with actual evidence, not predictions.

## Non-negotiable architecture
- All application generation calls go through `ModelGateway`; construct it via `app.models.factory.build_model_gateway`. Provider-specific clients belong only inside adapters. Embedding/reranking models are separate from generation providers.
- Model identity is `(provider, model)`. Preserve explicit provider/model propagation across Chat, RAG, agents, evaluation, benchmarks, experiments, regression and red team. Target, judge and attacker configurations must be independently selectable where applicable.
- Only free API usage is authorized for this project. Verify current model IDs, free entitlement, quotas and billing before any real call; do not silently fall back to paid routes. Local Ollama remains the default.
- Do not invent quality/latency profiles. Existing local route metadata is illustrative until provenance is established. Benchmark before promoting new models into constraint routing.
- Normalize provider-specific generation parameters at the provider boundary (`num_predict`, `max_tokens`, `think`, reasoning controls); do not assume arbitrary kwargs are portable.
- Preserve typed contracts, dependency injection, small modules, existing public APIs and backward compatibility unless a migration is explicitly agreed.

## Safety and reliability
- Never expose keys, environment contents, private prompts or sensitive artifacts. Keep `.env`, `data/`, logs and `mlflow.db` out of Git. Use mocked credentials in tests; never print real keys.
- Treat model output, retrieved documents and tool observations as untrusted. Parse structured actions strictly, validate arguments, authorize tools and bound execution. Do not treat restricted Python builtins as a sandbox. No external red-team targets without authorization.
- Fail explicitly on provider/agent errors; do not stringify `None` into a successful answer. Never report success from a malformed action or reasoning text.
- Do not claim distributed rate limiting, hardened sandboxing, live browser integration, production APIs or complete tracing unless verified in code and tests.

## Development and verification
Environment: Windows PowerShell, Python 3.14.x, `.venv`, Ollama at localhost:11434, 16 GB RAM, GTX 1650 4 GB. Prefer lightweight models and sequential real inference. From repo root:

```powershell
python -m pytest tests/test_config.py -q
```

Use the specific test file relevant to the change first. Then run `python -m pytest tests -q -m "not integration"` where appropriate (marker coverage must be checked; some real calls may be unmarked). Run full suite at milestone boundaries; previous full run took ~15 minutes. Mock HTTP and clocks; test errors, missing keys, provider parameter mapping, routing and edge cases. Real model/API smoke tests are opt-in. Dashboard entry: `app/dashboard/main.py`, with project root on PYTHONPATH. Do not launch chat_ui.py as a standalone app.

## Definition of done
Code and focused tests pass; actual test output recorded; no secrets or unrelated changes; known limitations documented; architecture boundaries preserved; STATE updated; ROADMAP acceptance criteria checked only with evidence. Ask before a commit/push. Keep documentation concise except LEARNING, which is intentionally a deep reference.

## Phase 4E closure operating note

Durable agent checkpoints are safe-boundary snapshots only. Preserve the
existing ownership token/generation when adding worker publication, and never
claim arbitrary exactly-once external tool execution. Dashboard API mode must
use shared clients and surface backend failures without silently creating an
embedded service. Record deterministic and real-infrastructure evidence
separately in the Phase 4E acceptance documents.
