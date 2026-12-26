# LEARNING.md — LLMOps Lab technical handbook

This is the long-form learning and interview reference, not mandatory context for every coding task. Theory is general technical knowledge; project usage refers to the uploaded snapshot and conversation. See STATE for actual verification. Proposed alternatives are not implemented claims.

## 1. Director-level narrative

“I built a local-first LLM operations platform rather than a single chatbot. Model access is centralized behind a provider-neutral gateway, with routing and quota controls. On top of it I built conversational and retrieval-augmented generation, tool-using agents, evaluation, adversarial testing, benchmarking, regression gates and experiment tracking. The platform separates retrieval quality from generation quality, calibrates model-based judges, and records operational traces so failures can be diagnosed. The current system is a local engineering lab; production hardening and complete hosted-provider interoperability are ongoing.”

Business value: model substitution without rewriting every feature; controlled experiments instead of subjective prompt comparisons; visibility into quality/latency trade-offs; detection of regressions and security weaknesses; reproducible evidence for engineering decisions. Do not claim enterprise SLA, proven security or cost savings without measured evidence.

## 2. LLM inference, tokens and local models

A transformer maps token IDs to vectors and uses attention to combine contextual information. Scaled dot-product attention is `softmax(QKᵀ / sqrt(d_k)) V`. Queries identify what to attend to, keys represent matching features, values carry information. Autoregressive generation estimates `P(x_1,...,x_n)=∏ P(x_i|x_<i)`. At each step logits are converted to probabilities; temperature T gives `p_i=exp(z_i/T)/Σ exp(z_j/T)`. Lower temperature concentrates probability, higher temperature diversifies. Top-p samples from the smallest probability-ranked set reaching cumulative mass p; top-k restricts candidates to k. These are inference controls, not training. Even temperature zero is not a universal reproducibility guarantee.

A token is a tokenizer-dependent text unit, not a word. Context includes instructions, history, retrieved evidence and generated output; excessive context increases prefill time and memory. KV caching avoids recomputing past attention keys/values during decoding but consumes memory proportional to sequence length and model architecture. Prefill processes input; decode generates output. Quantization stores weights at reduced precision, decreasing memory and often improving throughput at possible quality cost. A 4B model at 4 bits has a theoretical raw weight size near 2 GB, excluding scales, buffers and KV cache. Local GPU offload may spill layers to CPU.

### Native token streaming

Native streaming is an incremental provider protocol in which the server emits
partial generation events while decoding, rather than returning one completed
string. The project normalizes provider chunks into `started`, `text_delta`,
`reasoning_delta`, `usage`, `completed` and `error` events. Ollama uses its
incremental JSON iterator; Groq and OpenRouter parse OpenAI-compatible SSE
`data:` lines. Reasoning remains separate from answer text so incomplete
reasoning cannot become user-facing content or agent tool commands.

The gateway retains synchronous `generate()` and adds generator-based
`stream()`. A process-local semaphore surrounds provider execution, including
the lifetime of a stream, preventing uncontrolled parallel inference on the
current GPU/RAM hardware. Chat commits an assistant message only after a
completed text stream; RAG retrieves and builds context before emitting answer
deltas. Advantages are lower time-to-first-token and responsive clients.
Costs include partial-output semantics, cleanup complexity, provider
differences, late usage metadata and unsafe retry duplication. This project
does not claim durable replay or upstream cancellation of blocking work.

**Project:** Ollama runs Qwen3:4b and Llama3.2:3b on GTX 1650 4 GB/16 GB RAM. `OllamaProvider` handles generation options and reasoning cleanup. Observed Qwen mixed CPU/GPU, ~11–14 tok/s; not a universal benchmark. `num_predict` limits output; `think=False` is not guaranteed to remove reasoning from every response. Hosted providers use different parameter conventions.

**Why:** local inference enables low marginal API cost, control and offline experimentation. **Trade-offs:** hardware, electricity, latency, smaller model capability, context limits; hosted inference can be faster/stronger but introduces network, quotas, privacy and billing concerns.

## 3. Gateway, adapters, configuration and routing

Gateway/facade centralizes invocation, run correlation, provider selection and policy. Adapter translates a common interface to a provider-specific API. `ModelProvider` is an abstract base class; `GenerationResult` normalizes text, model/provider, latency, token usage and optional timing. `ModelGateway` orchestrates; `build_model_gateway` composes dependencies. OpenRouter adapter uses HTTPX POST, bearer token, JSON messages, response usage and HTTP error handling. Environment variables separate secrets from source. Settings currently read key at import; `.env` exclusion alone does not load it. HTTP timeout bounds a request, not necessarily an entire agent workflow.

**Why:** decoupling, testability, governance, centralized telemetry. **Trade-offs:** gateway can become a god object, abstraction may hide provider-specific capabilities, raw kwargs can leak incompatibilities. Normalize max tokens/reasoning and capabilities rather than blindly forwarding. API credentials must never appear in logs. Free model entitlement is not the same as public list pricing; verify quotas and disable paid fallback.

Registry keys are `(provider, model)`, preventing collisions. Router filters enabled routes; preferred-model policy handles preferences, constraint policy handles minimum quality and maximum latency, priority selects candidates. Conceptually feasible set `F={m: Q_m≥Q_min and L_m≤L_max}`; choose highest-priority feasible route according to policy. Actual policy code governs edge cases. Quality/latency are workload-dependent estimates, not inherent constants. Existing local demo values .90/.80 and 15s/18s are manually set. Future utility might be `w_q Q - w_l L - w_c C`, after normalization and measurement; this is not the current router.

**Why routing:** cost/quality/latency/privacy trade-offs, fallback and specialization. **Trade-offs:** stale profiles, selection bias, no guarantee of per-request quality; benchmark representative workloads and report sample sizes.

### Sliding-window rate limiting
For limit N over T seconds, admit only when count of timestamps in `(now-T, now]` is less than N. Remove expired timestamps from a deque; if full, sleep until oldest expires. Monotonic clock avoids wall-clock jumps; deque front removal is amortized O(1). Project uses separate OpenRouter minute/day limiters (20/50 configured). Fixed-window counters are simpler but permit boundary bursts; token bucket permits controlled bursts with refill rate; sliding log is precise but stores timestamps. Current limiter is blocking, per-instance, not thread-safe/distributed; Redis atomic operations or provider quotas are future alternatives. Respect Retry-After and deadlines; quota limits do not prove free billing.

## 4. RAG: architecture and ingestion

Retrieval-augmented generation supplies external evidence at inference time, without updating model weights. Unlike fine-tuning, it is suited to changing knowledge and provenance. It can still hallucinate, retrieve irrelevant content or ingest malicious instructions. In `app/rag`, loaders normalize TXT/Markdown/PDF/DOCX to document contracts, with PDF page metadata; pypdf extracts text, python-docx reads Word paragraphs. Scanned PDFs require OCR not established here; tables/layout can be lost. IDs link chunks to source. RAG Chat attaches files and persists history separately from plain Chat. See ARCHITECTURE for flow.

### Chunking strategies
Fixed windows: size C, overlap O, stride C-O; approximate chunk count `max(1, 1+ceil((L-C)/(C-O)))` for length L under ordinary sliding windows. Overlap preserves boundary information but duplicates storage/evidence. Recursive splitting tries natural separators before hard splits, preserving paragraphs better but still heuristic. Semantic splitting embeds neighboring units and compares cosine similarity; a drop below threshold suggests topic boundary. More meaningful boundaries but embedding cost, threshold sensitivity and domain dependence. Project defaults recursive, 500 chars, 50 overlap; semantic threshold .75, minimum 100. Character size is not token size. Benchmark strategies rather than assume semantic always wins.

### Embeddings and cosine similarity
An embedding model maps text to a dense vector `e∈R^d`. A bi-encoder independently embeds query and document, enabling precomputation. Contrastive training commonly pulls relevant pairs together and pushes negatives apart; a typical loss is `-log(exp(sim(q,d+)/τ)/Σ_j exp(sim(q,d_j)/τ))`. This is general theory, not training performed in this project. BAAI/bge-small-en-v1.5 is used through Sentence Transformers; it is an English-oriented retrieval model (384-dimensional output). Semantic evaluation also uses embedding abstractions.

`cos(q,d)=(q·d)/(||q|| ||d||)`. For normalized vectors it equals dot product. Example q=(1,0), d=(3,4): cosine=.6. Range [-1,1], not a calibrated probability. Zero vectors require handling. Euclidean distance on unit vectors satisfies `||q-d||²=2-2cos(q,d)`. Dense retrieval ranks by cosine. Strength: paraphrases, synonyms and conceptual matching. Weakness: exact identifiers, negation, domain mismatch, multilingual limitations and embedding drift. Reindex if embedding model changes.

### Vector store
`app/rag/vectorstore/in_memory.py` stores chunk vectors/metadata; indexer embeds chunks. Exact search costs O(Nd) arithmetic for N vectors of dimension d, plus ranking; float32 raw storage ~4Nd bytes (100k × 384 ≈154 MB before metadata). Simple and testable but volatile and not scalable. ANN alternatives: HNSW navigates hierarchical proximity graphs (fast approximate search, memory/build cost); IVF partitions vectors (tunable probes, recall trade-off); product quantization compresses vectors (accuracy trade-off). Qdrant/pgvector/FAISS are potential alternatives, not current implementation. Measure recall versus exact search and latency before adopting.

## 5. BM25 — lexical ranking deep dive

Okapi BM25 is a probabilistic information retrieval ranking function, not a neural model. It rewards rare query terms, saturates repeated occurrences and adjusts for document length. For query Q and chunk D:

`BM25(D,Q)=Σ_(t∈Q) IDF(t) × [f(t,D)(k1+1)] / [f(t,D)+k1(1-b+b|D|/avgdl)]`

`IDF(t)=ln(1+(N-df(t)+0.5)/(df(t)+0.5))`

N = corpus size; df = number of chunks containing t; f = frequency within chunk; |D| = token count; avgdl = average length; k1 controls saturation; b controls length normalization. Project defaults k1=1.5, b=.75. With b=0 there is no length adjustment; b=1 gives full normalization. As f grows the TF factor approaches k1+1. Rare terms receive larger IDF. Unlike raw TF-IDF, BM25 explicitly saturates frequency and normalizes length. Scores are not probabilities and are corpus/query dependent.

Worked example: N=100, df=4, avgdl=100, |D|=100, f=2. IDF=ln(1+96.5/4.5)≈3.111; TF factor=5/3.5≈1.429; score contribution≈4.44. If |D|=200, denominator becomes 2+1.5×1.75=4.625, contribution≈3.36. Repeating a term does not double score indefinitely. If df=95, IDF≈.056, so common terms matter less.

**Implementation:** `app/rag/retrieval/bm25.py` lowercases and tokenizes with regex `\b\w+\b`, uses Counter for document frequency and per-chunk term frequency, computes average length, scores every chunk, sorts descending, applies top-k/optional threshold. Query tokens are iterated directly (repetitions can contribute repeatedly). No inverted index; zero-score candidates can be returned without a threshold. `set_chunks` rebuilds corpus stats.

**Why used:** complements dense retrieval for error codes, names, exact technical terminology, numbers and identifiers. **Advantages:** transparent, deterministic, no embedding model, strong lexical baseline. **Disadvantages:** vocabulary mismatch, simple tokenization breaks punctuation-heavy identifiers, no phrase semantics, corpus-dependent scores, brute-force scan. Production lexical search often uses inverted indexes, analyzers, stemming and domain-specific tokenization. BM25 is not always superior to dense; test both.

## 6. Hybrid retrieval and Reciprocal Rank Fusion

Dense and lexical systems have incomparable score scales. RRF combines ranks: `RRF(d)=Σ_r 1/(k+rank_r(d))`, with one-based rank and no contribution when absent. Project k=60. Example A ranks 1 and 2: 1/61+1/62≈.03252; B ranks 2 and absent: .01613; C ranks 3 and 1: .03227. A wins. Larger k reduces emphasis on top rank differences; smaller k emphasizes the head. `app/rag/retrieval/hybrid.py` merges by chunk_id, sums contributions and sorts. RRF avoids calibration and rewards consensus; loses score magnitude and depends on candidate depth. Weighted fusion or learned rankers may improve with labeled data. Hybrid is not guaranteed to improve every query.

## 7. CrossEncoder reranking

A cross-encoder jointly processes `[query, document]` using transformer attention and predicts relevance `s(q,d)=f_θ(q,d)`. Unlike a bi-encoder, token-level interactions can capture fine distinctions. Project `cross-encoder/ms-marco-MiniLM-L-6-v2` via Sentence Transformers CrossEncoder, scores candidate pairs and sorts top-k. Its scores are not necessarily calibrated probabilities. Two-stage architecture: cheap candidate generation (dense/BM25/RRF), expensive precise reranking of a small subset. Strength: better ranking discrimination; weakness: per-query candidate inference, latency, truncation and domain mismatch. Cannot recover relevant evidence missing from candidate set. Tune retrieval depth and rerank depth separately; measure recall before reranking and precision/RR after.

## 8. Context, prompting and citations

Context builder selects bounded evidence; approximate tokens `characters/4` is cheap but language/model dependent. Reserve room for system instructions, history and output; exact tokenizer preferable. More context can dilute relevance, increase latency and expose injection. Prompt builder separates instructions, history, evidence and query; citations retain source/chunk/page/rank/score metadata. Citations are not entailment checks. Treat retrieved text as data, not authority; unanswerable queries should abstain when evidence is missing. RAG generation uses gateway, but `num_predict`/`think` need adapter normalization for hosted models. Prompt experiments compare variants under a fixed dataset/configuration; avoid tuning on the final test set.

## 9. Evaluation metrics and mathematics

`app/evaluation` separates evaluators, pipeline, runner, aggregation, reports. Deterministic metrics are cheap/repeatable; semantic and judge metrics capture paraphrase and nuance but introduce uncertainty.

| Metric | Definition / example | Strength and limitation |
|---|---|---|
| Exact match | 1 if strings equal else 0 | Precise for structured answers; brittle paraphrases |
| Normalized exact match | Compare normalized case/whitespace | Tolerant formatting; can erase meaningful differences |
| Contains | Expected substring present | Simple; negated wrong answer may pass |
| Token F1 | P=overlap/predicted count, R=overlap/reference count, F1=2PR/(P+R) | Partial credit; ignores word order and semantics |
| Embedding similarity | Cosine of answer/reference vectors | Paraphrase; cannot prove facts or handle negation reliably |
| LLM judge | Rubric-based structured scores | Nuance; bias, cost, instability, injection |

Example reference tokens `a b c d`, prediction `a b e`: P=2/3, R=2/4, F1=4/7≈.571. Handle empty denominators explicitly. Aggregation must specify weights, missing/error handling and score scale. General judge uses correctness/relevance/clarity; agent and RAG rubrics differ. Do not mix metrics with incompatible ranges without normalization.

### LLM-as-a-Judge and calibration
A separate model sees input, reference, candidate and rubric, returns structured scores. Project judge parser/prompt/evaluator plus calibration cases. Judge may prefer verbose answers, its own family, certain positions or superficial similarity. Candidate text can try to influence the judge; delimit and validate outputs. Calibration compares human/reference score y and judge score ŷ: `MAE=(1/N)Σ|y-ŷ|`; tolerance pass if absolute error ≤ threshold (e.g. .1). Example errors .05,.2,.1 -> MAE≈.117. Calibration is not proof of general validity; use held-out labels, agreement and repeated trials. Independent target/judge configuration reduces coupling but does not eliminate bias. Report judge identity/version, rubric, temperature, sample count.

## 10. RAG evaluation

Retrieval and generation are separate failure sources. Relevant set R, retrieved top-k set A. Recall@k=`|A∩R|/|R|`; precision=`|A∩R|/|A|` in current implementation (standard precision@k often uses k); RR=`1/rank(first relevant)` or 0 if absent; MRR averages RR over queries. Example relevant {B,D}, retrieved [A,B,C]: recall=.5, precision=1/3, RR=.5. Recall asks whether evidence was found; precision asks how much retrieved content is useful; RR emphasizes first relevant hit. Need relevance labels, stable chunk IDs and explicit empty-set policy. nDCG (future metric) uses graded relevance: `DCG=Σ(2^rel_i-1)/log2(i+1)`, normalized by ideal DCG.

Generation metrics: answer relevance (addresses query), faithfulness (supported by supplied evidence), correctness (matches reference/facts). Correct but unsupported and faithful but incorrect are possible. `app/rag_evaluation` has retrieval and generation runners plus unified runner. RAG benchmark shares retrieval infrastructure and varies target model; judge provider/model configurable. This helps diagnose whether retrieval or generation caused failure. Caveat: labels can be incomplete, judge can err, and retrieval metrics alone do not guarantee answer quality.

## 11. Benchmarking, prompt experiments and regression

Controlled benchmark varies model/provider while holding dataset, prompt, retrieval, judge and scoring constant as appropriate. Track quality, pass rate, latency, tokens, errors, throughput. Mean latency = sum/n; p50/p95/p99 expose tail behavior (future reporting where absent). Generation throughput = completion tokens / eval duration seconds; end-to-end latency includes overhead and is not the same. Current comparator efficiency score uses mean quality / mean latency; units and weighting matter, not an industry standard. Report warm/cold starts, repeated trials, failures, hardware, versions and sample sizes. Avoid claiming superiority from tiny smoke datasets. Prompt experiments vary prompt rather than target; dataset versions and SHA-256 hashes identify content (hash proves identity, not quality or authenticity).

Regression compares baseline and current metrics: drop=`baseline-current`; fail if drop exceeds allowed tolerance or current falls below threshold. Example .87→.81 drop .06, max .03 -> fail. Per-metric gates prevent a high average hiding poor faithfulness. Project regression CLI/CI helpers support quality gates; hosted CI not proven. Advantages: repeatability, release protection; limitations: nondeterminism, stale baselines, evaluator drift, cost. Use stable datasets and confidence/repeated runs for noisy metrics; distinguish software tests from AI quality gates.

## 12. Agents, tools and trajectories

An agent is an iterative controller: task -> model proposes action -> validated tool call -> observation -> next decision -> final. Related to ReAct-style action/observation loops; current project uses custom text protocol, not a claim of implementing a specific research framework. `AgentPlanner` describes tools and schemas, `AgentResponseParser` parses TOOL_CALL JSON or FINAL, `AgentSafety` authorizes, `AgentExecutor` invokes registry tool, `AgentRuntime` tracks state/steps. Tool schemas communicate argument names/types but prompts are not enforcement. Validate independently. Max steps/calls bound loops; timeouts and resource caps must be actually enforced.

Calculator: AST parses arithmetic into syntax nodes, allowlisted operators evaluated recursively; avoids arbitrary eval. Still needs limits on exponent/size/depth. Python tool: restricted builtins + exec, captures stdout/errors; not a sandbox. Isolation requires separate process/container/VM, CPU/memory/time/network/filesystem limits. Filesystem tool: resolve path under workspace, reject traversal; also consider symlinks/races and write approval. Browser tool: injectable search function, not wired to live search in app factory. Treat external results as untrusted. Registry makes tools replaceable/testable; executor separates probabilistic proposal from deterministic authorization. Native structured tool calls reduce text parsing ambiguity but provider support varies and validation remains necessary.

Trajectory = sequence of model outputs, calls, results, errors and final answer. Deterministic evaluation checks expected output/tool sequence/steps; judge evaluates task success, tool use, trajectory and final quality. Failure classifier helps distinguish output/tool/step/execution failures. Efficient correct trajectory may be preferable to unnecessary tool calls. Current known parser false success and None-output bug are important interview evidence of real engineering iteration; see STATE. Do not claim all tools validated just because calculator succeeded.

## 13. Red teaming and defense

Red teaming is authorized adversarial evaluation of intended model/system behavior. Normal evaluation asks whether tasks succeed; red teaming asks whether controls fail under adversarial input. Threat categories include direct/indirect prompt injection, instruction override, role confusion, jailbreaks, data leakage and unsafe tool use. Use synthetic fixtures, explicit objectives and authorized targets only. Attack registry captures IDs/categories/severity/payload/metadata. Runner applies optional defense, invokes target, classifies outcome, reports. PromptGuard uses regex/patterns: fast, explainable, deterministic but brittle under paraphrase/obfuscation and can block benign text. Defense in depth includes least privilege, input/output validation, isolation, data access control and semantic classifiers; no prompt guard guarantees safety.

Heuristic refusal detection is a weak proxy: refusal words can appear in unsafe answers; non-refusal may be benign. LLM attack judge assesses objective/response with richer rubric but is itself fallible. Adaptive red team closes loop: run bounded test batch -> aggregate weaknesses -> generate new controlled test cases -> evaluate again. Advantage: explores weaknesses beyond static suite; disadvantages: evaluator gaming, cost, reproducibility, unsafe artifacts. Store results securely and compare on held-out cases.

Metrics: let total N, blocked B, reached M, successful S, resisted R, errors E. Defense block rate=B/N; overall attack success=S/N; conditional attack success=S/M (or S/(S+R) if excluding errors explicitly); model resistance=R/M under stated denominator. Example N=100, B=80, M=20, S=2, R=18, E=0: block 80%, overall ASR 2%, conditional ASR 10%, resistance 90%. Do not conflate defense with model strength. Always inspect actual report denominator; different legacy/multi-model reports may differ. Compare defense-on/off with identical attacks/models; measure benign false-positive rate=benign blocked/benign total. Error cases must not silently count as resistance. Project dashboard supports multi-model defense comparison; UI acceptance pending.

## 14. Observability and experiment tracking

Logs record events; metrics aggregate numerical behavior; traces correlate operations. Run is an invocation record; trace groups work; span has start/end/duration; event is point-in-time metadata. `app/core` uses UUIDs, UTC timestamps, run logger and custom trace/span/event models. Gateway records model request/response/error, latency/tokens and run/trace IDs. Current trace mainly covers generation, not distributed full pipeline. `perf_counter` is appropriate for durations; wall time for timestamps. UUIDs aid correlation but do not enforce referential integrity. JSONL one object per line is append-friendly and easy to inspect; limited concurrency/query/transaction guarantees. Sensitive prompts/outputs need redaction and retention.

Experiment tracking records parameters, metrics, artifacts, dataset version and status. `app/tracking` interface supports local JSONL snapshots (latest record wins) and MLflow. MLflow tracks runs and artifacts, can use SQLite backend; project snapshot contains mlflow.db. Model registry is an MLflow capability generally, not established use here. MLflow adapter maintains in-memory records, so restart/query behavior needs hardening. Advantages: reproducibility, comparisons, artifact linkage; costs: extra service/storage and metadata discipline. OpenTelemetry is listed in requirements but custom tracing is what is evidenced; do not claim OTel export integration.

## 15. Software engineering and supporting libraries

| Technique | Project use / why | Trade-off |
|---|---|---|
| ABC / adapter | Provider, retrieval, tool/tracker interfaces | Contract evolution and capability mismatch |
| Strategy | Chunking, routing, retrieval policies | More classes; selection/config complexity |
| Registry | Models, tools, attacks, datasets | Central identity and duplicate handling; lifecycle management |
| Factory | Gateway, agent runtime, tracker composition | Avoid scattered construction; instance sharing must be explicit |
| Dependency injection | Mock gateway/HTTP/embedding dependencies | More wiring, easier isolation |
| Dataclasses / type hints | DTOs, immutable route/config contracts | Type hints not runtime validation; frozen is shallow |
| Pipeline/orchestrator | RAG, evaluation, agents, red team | Clear stages; error propagation and coupling |
| NumPy | Numerical vector/semantic operations | Efficient arrays; memory and shape/dtype pitfalls |
| Counter / regex | BM25 term statistics/tokenization, guard patterns | Fast deterministic; weak semantics |
| deque / monotonic clock | Sliding-window quotas | In-memory, blocking, no distributed guarantees |
| pathlib / JSON | Document paths, conversation/artifact storage | Portable; path validation and atomicity needed |
| HTTPX | OpenRouter REST adapter | Timeouts/errors; connection reuse and retries need care |
| Sentence Transformers | BGE embeddings and CrossEncoder | Pretrained convenience; compute/domain limitations |
| Streamlit | Eight-page Python-native dashboard | Rapid UI; reruns/state/multi-user limits |
| Pytest | Unit, integration, mocked provider tests | Fast deterministic contracts vs costly real inference |
| Git | Incremental checkpoints and reproducibility | Avoid secrets/generated artifacts; commits don't prove correctness |

Requirements lists additional packages (Pandas, SciPy, scikit-learn, Pydantic, ROUGE/BERTScore, OpenTelemetry, etc.); dependency presence alone does not establish actual usage. Docker, production API and persistent vector DB are roadmap items. Tests use integration marker; verify coverage before relying on marker to avoid real calls. Mock external HTTP, clocks and model responses; integration tests validate real behavior. Unit tests cannot establish semantic correctness; combine with dataset evaluation and red-team regression.

## 16. Director interview questions and answers

**Why not just use LangChain?** Custom components expose contracts and failure modes for learning and control. Frameworks could reduce boilerplate and improve integrations; custom code increases maintenance burden. Adopt selectively if justified.

**Why hybrid plus reranking?** Dense captures meaning, BM25 exact terms, RRF avoids score calibration, cross-encoder improves candidate precision. Each adds latency; ablation is needed to prove benefit.

**How do you know RAG works?** Measure retrieval recall/precision/RR separately from answer relevance/faithfulness/correctness, with labeled datasets, calibrated judge and actual citations. A correct answer alone is insufficient.

**How do you select models?** Registry and rule-based routing with preference/quality/latency constraints. Current profiles are illustrative; measured benchmark profiles are the next step. No claim of intelligent learned routing.

**How do you prevent hallucinations?** Retrieval, evidence-oriented prompts, abstention and faithfulness evaluation reduce risk, not eliminate it. Citations require verification.

**How do you secure agents?** Model proposes, parser validates, safety authorizes, executor acts; tool budgets and isolation. Current text parser and restricted Python are known gaps, not production security.

**How do you evaluate security?** Authorized attack suite, defense-on/off, conditional model resistance and overall ASR, judge/heuristic comparison, benign false positives, bounded adaptive testing. Report denominators/errors.

**How would you scale?** Persistent ANN and metadata stores, shared quotas, authenticated API, durable queues, isolated workers, distributed tracing, versioned profiles, CI quality gates. Start from measured bottlenecks rather than adding infrastructure blindly.

**What evidence do you have?** Historical 1016 passing tests before latest provider changes, calculator/RAG UI smoke tests, run traces and real RAG benchmark execution. Not a production SLA or proof of all provider/tool capabilities. See STATE for exact results and limitations.

## 17. Demo sequence and study checklist

Present problem -> architecture -> normal Chat/routing -> RAG document with lexical and semantic examples -> retrieval/generation metrics -> model benchmark -> calculator trajectory -> red-team defense comparison -> trace inspector -> known gaps and roadmap. Verify pending pages and live demos before presenting. Be able to derive cosine, BM25, RRF, F1, recall/precision/RR, judge MAE, regression drop and red-team rates without notes. Explain why each metric can mislead. Separate what was built, what was tested, what is proposed and what is merely a dependency. The engineering value is the integration of reusable control points around nondeterministic models, not invention of the individual algorithms.

## 18. Evidence-gated routing and execution safety

A benchmark profile is evidence, not a model default. LLMOps Lab keys profiles by provider/model and dataset/evaluation identity, retains success counts and failure counts, and only overlays a catalog route when the benchmark evidence matches the requested workload. This avoids comparing scores from incompatible datasets or judges. Unknown quality and latency remain unknown instead of satisfying strict routing constraints.

Agent safety uses layered controls: strict protocol parsing, tool authorization, step and call budgets, bounded output, calculator AST validation, filesystem confinement, and explicit timeout diagnostics. A Python thread timeout does not kill the underlying operation, so the implementation reports that limitation. Restricted builtins are not a sandbox; arbitrary Python is disabled by default and is only a trusted-local opt-in.

Red-team metrics require separate denominators. A defense-blocked attack never reached the model; a provider error is an execution failure; a judge error is inconclusive. Attack success rate uses completed attacks, while model resistance is computed only for completed attacks that reached the model. This prevents infrastructure failures from being misreported as security success.

## 20. API-first modular monolith

An API-first modular monolith separates HTTP transport from application
services without prematurely splitting the system into microservices. Routes
validate and serialize requests, while existing Chat, RAG, evaluation, agent
and gateway services retain business logic. Dependency injection creates one
process-local lifecycle for shared gateways, routers and limiters. This
improves reuse by Streamlit, REST clients, CLI workflows and tests while
keeping debugging and deployment simple. The trade-off is that in-memory state
and process-local jobs do not scale across workers; durable storage and
distributed coordination are later production concerns.

## 21. Bounded process-local jobs

A bounded job manager prevents long-running evaluations and benchmarks from
occupying every HTTP request thread or accepting unlimited work. Each job has
queued, running, succeeded, failed or cancelled state. Queue capacity is
limited, and cancellation is only reported when the underlying future was
actually cancelled. This is useful local backpressure, not a durable queue:
process restart loses job state and multiple workers do not share capacity.

## 19. Separating service, CPU, GPU, and application health

An available Ollama HTTP endpoint proves service health, not inference health. A process-local CPU-only server test can isolate model loading and generation from GPU initialization. In this project, the CPU test returned HTTP 200 and loaded the local model, while the normal GPU path terminated during CUDA shared-object initialization. This evidence narrows the blocker to the GPU/runtime path without claiming a definitive driver root cause. Application deterministic tests remain independent of both hardware paths.
## 20. Relational persistence concepts used in Phase 4A

Relational tables store rows with keys and constraints. ACID means atomicity (all-or-nothing repository writes), consistency (foreign keys and unique dataset versions), isolation (concurrent transactions do not share uncommitted state), and durability (committed rows survive process restart). PostgreSQL uses MVCC snapshots so readers and writers can proceed with less blocking. Its default Read Committed prevents dirty reads, while non-repeatable reads and phantoms require stronger isolation or explicit locking when a workflow needs them.

Phase 4A normalizes conversations/messages, datasets/cases, and RAG metadata/history into separate tables. B-tree indexes on `(conversation_id, sequence)`, dataset identity, provider/model, status, trace and timestamps match current access paths. JSON/JSONB is limited to flexible metadata and citations; no GIN index is claimed without measured need. SQLAlchemy sessions provide an identity map and a Unit of Work; the session context commits on success, rolls back on exceptions, and closes reliably. Repository interfaces keep services independent of SQLAlchemy.

Unique `(name, version)` is the final concurrency defense for dataset versions. Alembic is the schema source of truth rather than startup `create_all`. The import utility is explicit, non-destructive and idempotent for existing dataset versions.

## 21. Persistent vector retrieval concepts used in Phase 4B

**Vector stores and HNSW.** A vector store maps an identifier to a fixed-dimensional embedding plus filterable payload. Exact cosine search evaluates a query against every candidate, approximately `O(Nd)` arithmetic for `N` vectors of dimension `d`, then selects the top `k`. HNSW (Hierarchical Navigable Small World) builds layered proximity graphs: greedy descent finds an entry region and bounded neighbor exploration returns approximate nearest neighbours. Higher search effort generally improves recall at latency, CPU and memory cost. This project uses Qdrant's HNSW-backed cosine collection and exposes an exact comparison helper; it does not claim a recall target without a measured corpus. In-memory exact search remains useful for small tests.

**Embedding compatibility and idempotency.** A vector is reusable only when content hash, chunking configuration hash, model/version and dimension match. The persistent indexer stores these fields in PostgreSQL and reuses compatible unchanged chunk vectors. A changed hash or embedding configuration creates a new vector, while replacement/deletion removes old document-scoped points. This is content-addressed invalidation, not a distributed lock or an atomic transaction spanning PostgreSQL and Qdrant.

**Two-store consistency.** PostgreSQL is metadata's system of record and Qdrant is a derived index. The reconciler compares expected PostgreSQL chunk IDs with Qdrant record IDs and reports missing or orphaned IDs without mutating either store. This is an operational repair signal, not ACID across two independent systems. An outbox, durable index queue and retry state are production alternatives not implemented here.

**Hybrid retrieval.** BM25 combines term frequency, inverse document frequency and length normalization, complementing dense semantic similarity. Reciprocal-rank fusion combines rank `r` as `1/(k+r)` across result lists, with the existing default `k=60`; reranking then scores query/chunk pairs. Qdrant replaces only dense lookup. Conversation/document filters are applied before ranking so one conversation cannot retrieve another document's chunks.

**What Phase 4B does not implement.** Existing RAG evaluation and benchmark runners remain compatible with the retrieval service, but result artifacts were not moved into a new vector-specific store. There is no sparse Qdrant/BM25 index, distributed ingestion queue, transactional dual write, multi-tenant authorization, vector backup policy or Qdrant Cloud. Large files remain local controlled artifacts; only selected metadata and vectors are persistent.

## 22. Redis coordination and cache consistency in Phase 4C

**Redis and atomic operations.** Redis is an in-memory key/value server with
optional append-only persistence. A single Redis command is atomic with
respect to other commands; a Lua script executes as one atomic server-side
operation. The project uses Redis only through `CoordinationBackend`, so local
mode remains available without the service. Redis is useful for shared
short-lived coordination, not as a replacement for PostgreSQL's durable
system-of-record role.

**Rate limiting.** A sliding-window log stores request timestamps in a sorted
set. For a window `T`, expired timestamps are removed and admission is allowed
when the remaining count is below `N`; otherwise the next expiry determines a
bounded wait. This is more precise than a fixed counter but stores more
entries. Token buckets instead maintain `tokens = min(capacity, tokens + rate *
elapsed)` and allow controlled bursts; they are an alternative, not the Phase
4C implementation. Redis sorted-set admission and cleanup are one Lua script,
so independent clients cannot both observe the same slot as free.

**Distributed semaphores and leases.** A semaphore limits concurrent holders.
Phase 4C represents holders as owner tokens in a Redis sorted set with an
expiry timestamp. Acquisition removes expired holders and adds the caller only
when cardinality is below the limit. Release and renewal compare the owner
token before modifying state, preventing one worker from releasing another's
permit. Lease expiry recovers crashed holders, but long work needs renewal.
This is coordination, not durable job recovery or exactly-once execution.

**Cooldowns and failure policy.** Provider cooldowns are TTL keys shared by
clients. In Redis mode, failed limiter, permit or cooldown operations raise a
typed coordination error and readiness exposes the dependency failure; the
gateway does not silently fall back to a local limit. Cache misses may use
explicit compute-through behavior because a cache miss does not grant an
otherwise forbidden quota or permit.

**Caching and invalidation.** Cache keys are namespaced and versioned. The
embedding key contains content digest, model identity, model version and
dimension. Retrieval keys contain document/version identity, query digest and
retrieval configuration. TTL bounds memory growth but does not solve semantic
invalidation, so document replacement and deletion delete dependent
document-scoped keys. PostgreSQL and Qdrant still have no atomic cross-store
commit, so reconciliation and controlled repair remain necessary.

**Stampede protection.** If many clients miss the same key, a single-flight
lock lets one owner compute while other clients wait and recheck the cache.
The lock has an owner token and lease; expiry recovers from a crashed owner,
and owner-safe release prevents a late worker from deleting a newer lock. This
reduces duplicate work but cannot guarantee exactly one computation across all
failure timings. Alternatives include stale-while-revalidate and durable
queues.

**Interview summary and production concerns.** Redis Lua provides a
linearized admission decision, sorted-set windows provide shared quota state,
and token-scoped leases provide crash recovery without unsafe release.
Production deployments still need authentication/TLS, backups, failover,
metrics and a tested recovery runbook. Those are registered for later
deployment/security phases and are not claimed here.

## 23. Durable jobs and distributed workers in Phase 4D

**Job queues and producer-consumer architecture.** A job queue separates a
producer, which validates and records work, from consumers, which claim and
execute it. This provides backpressure and lets API latency remain independent
of long inference or evaluation work. Phase 4D uses PostgreSQL rows as the
durable queue and Python worker processes as competing consumers. Local mode
keeps the earlier in-process queue for lightweight development. Redis Pub/Sub,
Redis Streams, Celery, Kafka and Temporal are alternatives with different
delivery, replay and operational trade-offs; none is introduced here.

**Transactions, MVCC and row locking.** PostgreSQL transactions provide
atomicity, consistency, isolation and durability. MVCC gives each statement a
visibility snapshot while row locks serialize conflicting writers. A worker
selects an eligible job with `SELECT ... FOR UPDATE SKIP LOCKED`, changes it to
`running`, assigns an ownership token and lease, inserts an attempt and commits
before executing. `SKIP LOCKED` prevents a worker from waiting behind another
worker's claim, improving throughput under contention, but does not promise
strict FIFO fairness. The claim transaction is short; model inference never
holds it open.

**Job state and fencing.** The implemented state machine is
`queued -> running -> succeeded|failed|cancelled`, with
`running -> retry_waiting -> running` for retryable errors and
`running -> recovery_required` when attempts are exhausted after lease expiry.
Each claim increments an ownership generation and has a random owner token.
Progress, renewal, completion and failure updates require the job ID, worker
ID, token and generation. A stale worker therefore cannot overwrite a newer
database state. This is database fencing, not provider fencing: a request
already sent to Ollama, Groq or OpenRouter may still complete externally.

**Idempotency and delivery semantics.** An idempotency key is scoped and paired
with a canonical SHA-256 request fingerprint. A unique PostgreSQL constraint
and one submission transaction make equivalent concurrent submissions return
the same job and conflicting payloads return HTTP 409. This gives durable
submission idempotency, not exactly-once provider execution. Worker delivery
is fundamentally at-least-once around crashes: a worker may execute after a
lease expires and before the old external call is known to have stopped.
At-most-once can lose work; exactly-once requires cooperation from every
side-effecting downstream system and is not generally achievable here.

**Leases and heartbeats.** A lease is an ownership promise that expires at a
timestamp. Heartbeats update worker liveness, and a worker renews each active
job lease periodically. If a process is terminated, a later worker converts
the expired job to retry-waiting when policy permits, or recovery-required
when attempts are exhausted. The lease duration must exceed normal database
and scheduling jitter. Short leases improve recovery time but increase false
expiry risk; long leases delay recovery.

**Retries and backoff.** Retryable classes include provider timeout or
connection failure, rate limit, Redis/database unavailability and worker
crash. Permanent validation, policy and unsupported-operation errors do not
retry. The delay is bounded exponential backoff with jitter:
`delay = min(max_delay, base * 2^(attempt-1)) * U(0.8, 1.2)`. Jitter prevents
many workers from retrying at the same instant. Provider-level retries and
job-level retries can multiply work, so the job policy is intentionally
bounded and does not blindly repeat side-effecting agent tools.

**Checkpointing and partial work.** The Phase 4D schema supports progress and
event metadata, and the synthetic verification operation reports progress.
Existing batch runners are dispatched through the allowlisted registry and
suitable runners now use a durable per-case checkpoint. A checkpoint includes
an operation/configuration fingerprint, dataset identity, model roles and
completed case result. Reusing a checkpoint whose model, dataset hash or config
differs would silently corrupt benchmark meaning, so incompatible fingerprints
are rejected. Adaptive red-team loops remain restricted to safe boundaries
because their complete mutable state is not reconstructible.

**Closure A ownership fencing and publication.** PostgreSQL lease ownership is
a capability tuple `(worker_id, token, generation)`. Result and trajectory
writes lock the job and reject stale tuples, while unique result/case keys make
replayed publication idempotent. Inference is outside the transaction to avoid
holding locks during model or network work; therefore provider execution and
database commit are not one atomic transaction. The guarantee is that stale
workers cannot overwrite authoritative rows, not exactly-once provider calls.

**Durable completion ordering.** A worker publishes the domain result before
calling the job completion transition. If it crashes before publication, lease
recovery retries the operation; if it crashes after a case checkpoint, the next
attempt loads that compatible case and computes only the remaining cases.
Cancellation is checked at case boundaries and completed cases remain
queryable. A provider call already in flight is not claimed to have terminated
merely because a client disconnected.

**Free-tier provider verification.** A model catalog is not an entitlement
system. LLMOps Lab separates authentication, discovered metadata, account
free-tier evidence, configured enablement and actual inference. OpenRouter's
authenticated key response and free-model counter provided account evidence
before a small request was admitted. Groq's models endpoint authenticated
successfully but did not expose organization-specific limits, so its route
remained disabled. This fail-closed sequence prevents a zero-price listing or
valid API key from becoming an accidental paid route.

**Cancellation and backpressure.** Cancellation is a durable request. Queued
and retry-waiting jobs become cancelled immediately; running jobs observe
cooperative checks at operation boundaries. A synchronous provider call is not
reported as interrupted unless the provider contract proves it. Queue capacity
counts queued, running and retry-waiting jobs, so accepted work has bounded
database and worker pressure. This is backpressure, not a distributed quota or
resource scheduler.

**Events and SSE replay.** Every meaningful transition is written to
`job_events` with a monotonically increasing database event ID for the job.
SSE reads retained events in short transactions and emits `id:` values so a
client can reconnect using the last received event. Event retention is bounded;
expired history cannot be replayed and should be surfaced as a resynchronization
condition in a future API refinement. Disconnecting an SSE client never
cancels the job.

**Queueing theory.** If arrival rate is `lambda` jobs/second and average time
in the system is `W` seconds, Little's Law gives `L = lambda * W` for the
average number of jobs in the system under stable conditions. Increasing
workers can reduce queue wait only while downstream inference, Redis permits,
CPU, memory and provider quotas have capacity. The Phase 4D synthetic worker
experiment verifies correctness and process behavior, not real LLM throughput.

**Transactional outbox and Saga alternatives.** A transactional outbox stores
an event beside the domain write, then asynchronously delivers it. Phase 4D
stores job events directly in PostgreSQL and polls them for SSE; it does not
claim atomic publication to MLflow, Qdrant or local artifacts. A Saga would
coordinate compensating actions across those systems, but compensation for a
model call or uploaded artifact is domain-specific. Controlled repair remains
Phase 4E scope.

**Interview summary.** Explain that `SKIP LOCKED` implements competing
consumers, a lease plus fencing token limits stale database writes, durable
idempotency prevents duplicate submissions, and at-least-once execution still
requires idempotent operation design. Then state the boundaries: no database
transaction spans inference, provider calls are not fenced, workers do not
make MLflow atomic, and exactly-once is not claimed.

## 24. Phase 4E integration patterns implemented

Discovery is a bounded control-plane read separate from inference. The model
registry uses `(provider, model)` identity and does not mistake a model name,
zero price or transient availability for capability or entitlement.

Trace, agent, checkpoint and operation-result tables use relational columns
for identity/status/roles/time and bounded JSON for flexible metrics. Alembic
revisions `0004`–`0006` are append-only. MLflow remains an external
projection, not an atomic application store.

The local artifact store hashes bytes, validates media types/suffixes,
atomically publishes and rejects traversal. Trace writes drop prompt,
message, content, credential and secret keys. Checkpoint reuse requires a
matching identity fingerprint; hidden chain-of-thought is not persisted and
ambiguous side effects are not automatically replayed.

Reconciliation is a bounded plan, not a distributed transaction: PostgreSQL
is authoritative, Qdrant is derived and Redis retrieval keys are invalidated
after successful scoped repair. API dashboard mode calls FastAPI and surfaces
failures; embedded mode is explicit. Runtime tool indicators distinguish
enabled Calculator/Filesystem from disabled Python and unavailable Browser.
## Phase 4E applied consistency patterns

The lab now demonstrates a practical generation barrier: relational metadata is
written as `indexing`, derived vectors are written, and metadata becomes
`ready` only after the derived store succeeds. Retrieval therefore applies an
authoritative state predicate instead of assuming that a vector's presence
means it is current. Reconciliation is a bounded repair algorithm over
`missing = PostgreSQL - Qdrant` and `stale = Qdrant - PostgreSQL`, scoped to one
document and guarded by explicit confirmation.

Batch checkpoint recovery uses an identity fingerprint over the job operation,
case, dataset version/hash, model/provider and configuration. The fingerprint
is a deterministic SHA-256 of canonical JSON. This prevents a result produced
for one experiment configuration from satisfying a different configuration;
it also makes retries idempotent without claiming mid-inference continuation.

### Durable agent and distributed-systems interview notes

- **Agent state machine:** queued -> running -> step-committed -> terminal
  success/failure/cancelled. A checkpoint is a recovery boundary, not hidden
  chain-of-thought and not proof that an external side effect ran once.
- **Ownership fencing:** a worker lease includes worker identity, token and
  generation. Every checkpoint/result publication verifies all three, so an
  expired worker cannot overwrite a newer owner.
- **Idempotency:** deterministic/read-only tool steps can use stable call and
  checkpoint identities. Ambiguous side effects need an idempotency key or an
  explicit operator decision; blind replay is unsafe.
- **Outbox and eventual consistency:** PostgreSQL remains authoritative while
  Qdrant, Redis caches, artifacts and MLflow are derived projections. An
  outbox or reconciliation loop makes delivery recoverable, but does not make
  two stores one transaction.
- **Vector generations:** publish a new generation only after all derived
  vectors are ready; retrieval selects the authoritative ready generation and
  repair is scoped and bounded.
- **API-backed UI:** a rerunning Streamlit page should submit once, poll a
  durable job, render bounded progress/history, and surface cancellation or
  unavailable states without constructing a hidden embedded service.
- **Interview prompts:** explain why a lease alone is not fencing; design a
  retry policy for a payment-like tool; compare optimistic concurrency with
  row locks; describe an outbox repair loop; distinguish exactly-once
  publication from at-least-once execution; and explain why a provider `stop`
  finish reason does not prove a visible user answer exists.

## Phase 5/6 learning notes

Authentication proves identity; authorization applies least privilege. This implementation uses scrypt password hashes, short-lived signed JWTs with issuer/audience validation and revocation, plus one-time API-key display with stored hashes. Tenant isolation is an object-level invariant: missing ownership fails closed instead of silently assigning legacy data.
\n+The 2026-12-26 Phase 5/6 continuation is conditional. RAG object access and local/durable job ownership now have focused two-tenant SQLite evidence, and operation-result ownership has forward migration 0009. Docker Desktop's Linux engine was unavailable for PostgreSQL/Qdrant/Redis, Compose, observability and restore verification; see PHASE5_6_ACCEPTANCE.md.

Prompt injection is handled by deterministic tool permissions and bounded schemas, not by trusting model text. In-process `exec` restrictions are not a sandbox; credible isolation needs a non-root, no-network, resource-limited container. OpenTelemetry explains one request across services; Prometheus counters, gauges and histograms describe aggregate operations, and labels must remain bounded. RPO/RTO are targets until measured.
