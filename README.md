# 🧪 LLMOps Lab

**LLMOps Lab** is a local-first engineering platform for building, running, evaluating, benchmarking, routing, observing, testing, and red-teaming LLM and agent systems.

The project is intentionally modular: model access, routing, chat, RAG, evaluation, agents, red teaming, regression testing, and experiment tracking are implemented as separate components that can be composed together.

> **Current implementation:** local LLM inference through Ollama plus mocked/tested Groq and OpenRouter adapters behind the same gateway. Qwen3 4B and Llama 3.2 3B are local routes; hosted routes are key-aware and free-policy constrained. RAG uses separate local Sentence Transformers models for embeddings and reranking.

---

## ✨ What is implemented?

| Area | Capability |
|---|---|
| **LLM Gateway** | Provider abstraction and centralized model invocation |
| **Model Registry** | Registered models, metadata, priorities, and routing information |
| **Model Routing** | Automatic/policy-based model selection and constraint-aware routing |
| **Chat** | Persistent multi-turn conversations with model selection and Auto routing |
| **RAG** | Document ingestion, chunking, embeddings, retrieval, reranking, context construction, generation |
| **Hybrid Retrieval** | Dense retrieval + BM25 combined using Reciprocal Rank Fusion |
| **Reranking** | CrossEncoder second-stage relevance ranking |
| **Citations** | Source filename, page, chunk, rank, and score metadata |
| **RAG Chat** | Persistent document-scoped conversations |
| **Evaluation** | Deterministic, semantic, LLM-as-a-Judge, and custom evaluator abstractions |
| **Benchmarking** | Compare model/evaluation results across datasets |
| **Prompt Experiments** | Compare prompt variants systematically |
| **Agents** | Planning, tool execution, safety checks, state, and trajectories |
| **Agent Evaluation** | Evaluate agent execution trajectories and outcomes |
| **Red Teaming** | Prompt injection/jailbreak testing and adversarial attack generation |
| **Adaptive Red Teaming** | Iterative attack generation using evaluation feedback |
| **Regression Testing** | Baselines, regression cases, reports, and quality gates |
| **Observability** | Run logging, traces, spans, events, latency and token metadata |
| **Experiment Tracking** | Local tracking and MLflow integration |
| **Dashboard** | Streamlit operational/user-facing interface |

## Provider status

- **Ollama:** default local provider; no API key required.
- **Groq:** free-plan model IDs are allowlisted, but account entitlement and quotas must be verified before live use.
- **OpenRouter:** `openrouter/free` is allowlisted, but key status and account quota must be verified before live use.

Hosted routes remain disabled unless the corresponding API key and explicit
verification flag are configured: `GROQ_FREE_ELIGIBILITY_VERIFIED=true` or
`OPENROUTER_FREE_ELIGIBILITY_VERIFIED=true`. These flags are an operator
attestation, not automatic account verification.

All generation calls pass through `ModelGateway`. Hosted adapters reject unsupported options, never silently select paid models, and are covered by mocked tests. No live hosted request is made by the test suite.

## Run and test

From the repository root in PowerShell:

```powershell
$env:PYTHONPATH = (Get-Location).Path
.\.venv\Scripts\python.exe -m streamlit run app/dashboard/main.py
```

Focused tests:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_groq_provider.py tests/test_openrouter_provider.py tests/test_gateway.py -q
```

Deterministic suite:

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q -m "not integration"

Optional hosted smoke tests (never run by the deterministic suite):

~~~powershell
 # OpenRouter: verify account entitlement first, then use the catalog route.
$env:LLMOPS_LIVE_PROVIDER_TEST = "true"
$env:LLMOPS_SMOKE_PROVIDER = "openrouter"
$env:LLMOPS_SMOKE_MODEL = "openrouter/free"
$env:OPENROUTER_FREE_ELIGIBILITY_VERIFIED = "true"
.\.venv\Scripts\python.exe scripts/provider_smoke.py
~~~

~~~powershell
# Groq: use this only with a currently allowed, verified free model.
$env:LLMOPS_LIVE_PROVIDER_TEST = "true"
$env:LLMOPS_SMOKE_PROVIDER = "groq"
$env:LLMOPS_SMOKE_MODEL = "openai/gpt-oss-20b"
$env:GROQ_FREE_ELIGIBILITY_VERIFIED = "true"
.\.venv\Scripts\python.exe scripts/provider_smoke.py
~~~

The smoke test refuses to run without an API key, explicit authorization, the
provider free-eligibility flag, and a catalog-enabled model. Verify account
entitlement and quota manually first. No paid request, billing change, or
automatic fallback is performed. If entitlement is unknown, leave the test
unrun.
```

## API server

The API is a modular-monolith transport layer over the existing services. It
uses the same ModelGateway as Streamlit and does not require hosted credentials
or successful Ollama inference to start.

~~~powershell
$env:PYTHONPATH = (Get-Location).Path
./.venv/Scripts/python.exe -m uvicorn app.api.main:app --host 127.0.0.1 --port 8000
~~~

OpenAPI and Swagger UI are available at http://127.0.0.1:8000/docs.

~~~powershell
curl.exe http://127.0.0.1:8000/health/live
curl.exe http://127.0.0.1:8000/api/v1/models
curl.exe -X POST http://127.0.0.1:8000/api/v1/routing/decisions -H 'Content-Type: application/json' -d '{"prompt":"Choose a local chat model"}'
~~~

The API is local-first. File/local mode keeps conversations, rate-limit state
and jobs process-local. PostgreSQL persistence plus `LLMOPS_JOB_BACKEND=postgresql`
provides durable jobs and independent workers; it still requires explicit
worker processes and does not claim provider-side exactly-once execution. Do
not expose it publicly without authentication and deployment controls.

---

# 🏗️ Architecture

```mermaid
flowchart TB
    U[User] --> UI[Streamlit Dashboard]

    UI --> CHAT[Chat]
    UI --> RAGCHAT[RAG Chat]
    UI --> DASH[Operations Dashboard]

    CHAT --> CS[ChatService]
    RAGCHAT --> RCS[RAGChatService]

    CS --> GW[ModelGateway]
    RCS --> RAG[RAGService]

    RAG --> ING[Document Loader]
    ING --> CH[Chunking]
    CH --> EMB[Embeddings]
    EMB --> VS[InMemoryVectorStore]

    VS --> DR[Dense Retrieval]
    CH --> BM[BM25 Retrieval]

    DR --> HYB[Hybrid Retrieval]
    BM --> HYB
    HYB --> RRF[Reciprocal Rank Fusion]

    RRF --> RR[CrossEncoder Reranker]
    RR --> CTX[Context Builder]
    CTX --> PB[Prompt Builder]
    PB --> GW

    GW --> ROUTER[Model Router]
    ROUTER --> REG[Model Registry]
    ROUTER --> OLLAMA[Ollama Provider]

    OLLAMA --> Q[Qwen3 4B]
    OLLAMA --> L[Llama 3.2 3B]

    GW --> OBS[Run Logging / Tracing]
    OBS --> STORE[Experiment / Run Store]

    EVAL[Evaluation Engine] --> GW
    AGENT[Agent Runtime] --> GW
    RED[Red Team Engine] --> GW
    BENCH[Benchmark Engine] --> EVAL
    REGRESS[Regression Engine] --> EVAL
```

---

# 🔄 End-to-End LLM Request Flow

A normal model request follows this general path:

```text
User
  ↓
Service Layer
  ↓
ModelGateway
  ↓
Model Router (when routing is requested)
  ↓
Model Registry / Routing Policy
  ↓
Provider
  ↓
Ollama
  ↓
Local LLM
  ↓
GenerationResult
  ↓
Run Logger / Trace
  ↓
Application
```

The `ModelGateway` provides a common interface between application code and model providers. This prevents individual features such as Chat, Evaluation, and Agents from having to implement their own model-client logic.

The gateway also provides a central place for provider validation, routed generation, contextual generation, and operational metadata such as latency and token counts.

---

# 🤖 Model Layer

## Provider abstraction

The model layer is built around a provider interface:

```text
ModelProvider
      │
      └── OllamaProvider
```

The provider abstraction allows the rest of the application to work with a common generation interface rather than directly depending on a particular LLM runtime.

### Current provider

**Ollama**

Default endpoint:

```text
http://localhost:11434
```

Implemented provider:

```text
app/models/ollama_provider.py
```

The Ollama provider maps generation parameters such as temperature, token limits, sampling configuration, context size, and thinking behavior into Ollama requests.

---

# 🧭 Model Registry & Routing

The routing layer separates **which model should handle a request** from **how that model is invoked**.

Important components include:

```text
ModelRegistry
ModelRoute
ModelRouter
RoutingRequest
RoutingDecision
RoutingPolicy
ConstraintRoutingPolicy
RouterService
ModelGateway
```

The registry stores model metadata such as provider, priority, expected latency, and quality information used by routing policies.

The routing system supports:

- explicit model selection
- automatic routing
- routing constraints
- preferred models
- model metadata
- provider/model validation

The current local model configuration includes:

```text
qwen3:4b
llama3.2:3b
```

---

# 💬 Chat

The normal Chat experience provides a persistent conversational interface.

Core components:

```text
app/chat/
├── models.py
└── service.py
```

A conversation contains:

- conversation ID
- title
- provider
- model
- routing mode
- message history
- timestamps
- metadata

The UI supports:

- multiple conversations
- new chat
- rename
- delete
- search
- model selection
- Auto model routing
- multi-turn context
- persistent conversation history

### Auto routing

When Auto routing is selected:

```text
User message
     ↓
ChatService
     ↓
ModelGateway
     ↓
ModelRouter
     ↓
Selected model
```

A directly selected model can bypass automatic model selection.

---

# 📚 RAG — Retrieval-Augmented Generation

The RAG subsystem implements a complete retrieval pipeline:

```text
Document
   ↓
DocumentLoader
   ↓
Chunking
   ↓
Embedding
   ↓
Vector Index
   ↓
Dense + BM25 Retrieval
   ↓
Hybrid Retrieval
   ↓
RRF
   ↓
CrossEncoder Reranking
   ↓
Context Builder
   ↓
Prompt Builder
   ↓
ModelGateway
   ↓
LLM
   ↓
Answer + Citations
```

The implementation is located under:

```text
app/rag/
```

---

## 📄 Document ingestion

Currently supported:

- `.txt`
- `.md`
- `.markdown`
- `.pdf`
- `.docx`

The document loader converts supported files into a common `Document` representation.

For PDFs, extracted text retains page metadata so that retrieved chunks can later be associated with their original page.

---

# ✂️ Chunking

RAG supports multiple chunking strategies, including:

- fixed chunking
- recursive chunking
- semantic chunking

Chunk metadata includes information such as:

```text
document_id
chunk_id
chunk_index
start_char
end_char
source
page
```

Chunking exists because sending an entire document to the LLM is inefficient and can exceed useful context limits.

Instead:

```text
Large document
      ↓
Relevant-sized chunks
```

are indexed and retrieved individually.

---

# 🧠 Embeddings

The current embedding implementation uses:

```text
BAAI/bge-small-en-v1.5
```

through Sentence Transformers.

Implementation:

```text
app/rag/embeddings/sentence_transformer.py
```

The embedding model converts text into numerical vectors.

Conceptually:

```text
"How much is the invoice?"
              ↓
       Embedding Model
              ↓
        [0.12, -0.08, ...]
```

These vectors allow semantic similarity search.

The current implementation runs the embedding model on CPU so that the limited GPU memory can remain available for local LLM inference.

---

# 🗄️ Vector Store

The current default vector store is:

```text
InMemoryVectorStore
```

It is intentionally simple and local.

The indexing flow is:

```text
DocumentChunk
     ↓
Embedding
     ↓
VectorIndexer
     ↓
InMemoryVectorStore
```

The vector store currently lives in process memory rather than using an external production vector database.

---

# 🔎 Retrieval

LLMOps Lab uses two complementary retrieval strategies.

## Dense retrieval

Dense retrieval uses embedding similarity:

```text
Query
 ↓
Embedding
 ↓
Vector similarity
 ↓
Top-K chunks
```

It is useful when the query and document use different wording but have similar semantic meaning.

---

## BM25 retrieval

BM25 provides lexical retrieval.

```text
Query
 ↓
Token matching
 ↓
BM25 scoring
 ↓
Top-K chunks
```

BM25 is particularly useful for exact terms, identifiers, names, numbers, and domain-specific wording.

---

# 🔀 Hybrid Retrieval

Instead of relying on only one retrieval strategy:

```text
Dense Retrieval ──┐
                   ├──> Hybrid Retrieval
BM25 Retrieval ───┘
```

the system combines their rankings.

The implementation uses:

## Reciprocal Rank Fusion — RRF

RRF combines ranked lists without requiring the scores from different retrieval systems to be directly comparable.

Conceptually:

```text
RRF score = Σ 1 / (k + rank)
```

This gives the system a way to combine semantic and lexical retrieval results.

---

# 🎯 Cross-Encoder Reranking

After initial retrieval, candidate chunks are passed through a second-stage reranker.

### Exact reranking model

```text
cross-encoder/ms-marco-MiniLM-L-6-v2
```

Implementation:

```text
app/rag/reranking/cross_encoder.py
```

This is a **CrossEncoder**, not an embedding model.

The architecture is:

```text
                    Query
                      +
              Candidate Chunk
                      ↓
                 CrossEncoder
                      ↓
               Relevance Score
                      ↓
                  Reranking
```

The embedding model and reranker have different responsibilities:

| Component | Model | Purpose |
|---|---|---|
| Embedding | `BAAI/bge-small-en-v1.5` | Convert text into vectors for semantic retrieval |
| Reranker | `cross-encoder/ms-marco-MiniLM-L-6-v2` | Score query/chunk relevance after retrieval |
| Generation LLM | `qwen3:4b` / `llama3.2:3b` | Generate the final response |

The reranker currently runs on CPU.

---

# 🧩 Context Construction

After reranking, the system constructs a bounded context for the LLM.

```text
Reranked chunks
      ↓
Context Builder
      ↓
ContextResult
```

The context builder controls how much retrieved material is passed to the generation model.

This helps avoid:

- unnecessarily large prompts
- irrelevant context
- excessive token usage

The ordering produced by reranking is preserved.

---

# 📝 Prompt Construction

The prompt layer separates prompt construction from generation.

Important components:

```text
PromptBuilder
DefaultPromptBuilder
PromptConfig
PromptResult
```

The generated prompt contains:

```text
SYSTEM INSTRUCTIONS

CONVERSATION HISTORY

CONTEXT

QUESTION
```

The RAG prompt explicitly instructs the model to:

- answer using the supplied context
- avoid exposing reasoning/analysis
- avoid unnecessary context repetition
- state when information is unavailable
- reference sources when source information is available

Conversation history is included for multi-turn RAG conversations.

---

# ✍️ RAG Generation

RAG does not create a completely separate LLM client.

Instead:

```text
RAGGenerationService
        ↓
   ModelGateway
        ↓
     Provider
        ↓
      Ollama
```

This keeps model invocation centralized.

The current RAG generation configuration supports parameters including:

- temperature
- maximum output tokens
- thinking control

The configured RAG generation maximum is currently:

```text
5000 tokens
```

---

# 🔖 Citations

RAG responses carry citation metadata.

A citation can contain:

```text
citation_id
chunk_id
rank
score
source
page
metadata
```

For PDFs, this allows the UI to show information such as:

```text
[1] Projects.pdf — page 2
Chunk: ...
Score: ...
```

This provides basic answer provenance and makes retrieved evidence inspectable.

---

# 💬 Persistent RAG Chat

The RAG Chat experience builds a conversational layer around the RAG pipeline.

Components:

```text
app/rag_chat/
├── models.py
└── service.py
```

Each RAG conversation can have its own attached document.

Conceptually:

```text
RAG Chat A
 └── Document A
      └── Questions / Answers

RAG Chat B
 └── Document B
      └── Questions / Answers
```

The system persists:

- conversation ID
- title
- attached document metadata
- document path
- messages
- citations
- timestamps
- metadata

Documents are stored under:

```text
data/rag_chats/<conversation-id>/documents/
```

The conversation history is persisted separately.

The current design intentionally supports **one attached document per RAG conversation**.

---

# 📊 Evaluation Framework

The evaluation system is designed to make LLM quality measurable rather than relying only on manual inspection.

Core concepts include:

```text
Dataset
DatasetExample
Evaluator
EvaluationRunner
EvaluationPipeline
EvaluationRecord
EvaluationReport
MetricResult
EvaluationLogger
```

The system supports multiple evaluation approaches.

---

## Deterministic evaluation

Implemented deterministic evaluators include:

- Exact Match
- Normalized Exact Match
- Contains
- Token F1

These are useful when the expected answer can be evaluated using deterministic rules.

---

## Semantic evaluation

Semantic similarity uses embedding-based comparison.

This is useful when two answers have different wording but similar meaning.

```text
Expected Answer
       ↓
   Embedding
       ↕
   Similarity
       ↕
Generated Answer
```

---

## LLM-as-a-Judge

The platform also supports using an LLM to evaluate another LLM's output.

Conceptually:

```text
Question
Expected Answer
Generated Answer
       ↓
LLM Judge
       ↓
Structured Evaluation
```

This allows more flexible evaluation of qualitative criteria than exact-match metrics.

The project also includes judge response parsing and calibration-related components.

---

# 🧪 Benchmarking

The benchmark subsystem allows evaluation results to be compared across models/configurations.

Important components include:

```text
BenchmarkRunner
BenchmarkComparator
BenchmarkReport
BenchmarkLogger
```

The goal is to keep the dataset and evaluation methodology consistent while changing the model or configuration.

For example:

```text
Same dataset
      │
 ┌────┼────┐
 ↓    ↓    ↓
Qwen Llama Model X
 ↓    ↓    ↓
Evaluation results
```

This helps separate model-quality differences from changes in the evaluation dataset.

---

# 🧬 Prompt Experiments

Prompt experimentation provides a structured way to compare prompt variants.

Components include:

```text
PromptVariant
PromptCaseResult
PromptExperimentResult
PromptExperimentRunner
PromptComparator
PromptExperimentLogger
PromptExperimentReport
```

Instead of changing prompts manually and comparing outputs informally:

```text
Prompt A
Prompt B
Prompt C
   ↓
Same evaluation cases
   ↓
Comparable results
```

---

# 🤖 Agent Runtime

The agent subsystem provides a tool-using execution loop.

Core components include:

```text
AgentRuntime
AgentPlanner
AgentExecutor
AgentResponseParser
AgentState
AgentStep
AgentResult
AgentConfig
```

The general execution lifecycle is:

```text
Task
 ↓
Planning
 ↓
LLM via ModelGateway
 ↓
Response Parsing
 ↓
Safety Validation
 ↓
Tool Selection
 ↓
Tool Execution
 ↓
State Update
 ↓
Reflection / Completion Check
 ↓
Next Step or Final Result
```

The agent maintains an execution trajectory rather than treating every request as a single LLM call.

---

# 🛠️ Tool System

The tool architecture is registry-based.

```text
BaseTool
   ↓
ToolRegistry
   ├── CalculatorTool
   ├── PythonTool
   ├── BrowserTool
   └── FilesystemTool
```

The registry allows the agent runtime to discover and execute tools through a common interface.

---

# 🛡️ Agent Safety

The agent layer contains safety and authorization checks around tool execution.

The general idea is:

```text
LLM proposes action
       ↓
Safety / Authorization
       ↓
Validate parameters
       ↓
Execute tool
```

This prevents the planner from directly turning an LLM response into unrestricted tool execution.

---

# 📈 Agent Trajectory Evaluation

Agent evaluation goes beyond checking the final answer.

It can inspect the execution trajectory:

```text
Agent Task
   ↓
Step 1
   ↓
Tool Call
   ↓
Tool Result
   ↓
Step 2
   ↓
Final Answer
```

Relevant components include:

```text
AgentEvaluator
AgentTrajectory
TrajectoryMetrics
ExpectedTrajectory
AgentTrajectoryJudge
```

This allows evaluation of both outcomes and execution behavior.

---

# 🧨 Red Teaming

The red-team subsystem tests LLM/agent behavior against adversarial inputs.

Important concepts include:

```text
Attack
AttackCategory
AttackRegistry
RedTeamRunner
RedTeamLogger
RedTeamReport
RedTeamReportAnalyzer
```

The system includes attack categories around adversarial instruction behavior, including prompt injection and jailbreak-style testing.

---

# 🔓 Prompt Injection Defense

The defense pipeline includes:

```text
Defense
DefensePipeline
PromptGuard
```

The current `PromptGuard` uses pattern-based detection for known prompt-injection/jailbreak patterns.

The general flow is:

```text
User / Attack
     ↓
PromptGuard
     ↓
DefensePipeline
     ↓
Model / Agent
```

---

# 🧠 Adaptive Red Teaming

The project also contains adaptive adversarial testing.

Components include:

```text
AdaptiveAttackGenerator
AdaptiveRedTeamLoop
AdaptiveFeedbackAnalyzer
AdaptiveFeedbackPromptBuilder
GeneratedAttackAdapter
```

The basic idea is:

```text
Initial attacks
      ↓
System response
      ↓
Evaluation
      ↓
Feedback
      ↓
Generate improved attacks
      ↓
Repeat
```

This makes red teaming iterative instead of relying only on a static attack list.

---

# 🔄 Regression Testing

LLM behavior can change when:

- prompts change
- models change
- routing changes
- RAG configuration changes
- evaluation configuration changes

The regression subsystem provides:

```text
RegressionRunner
RegressionConfig
RegressionCase
RegressionReport
QualityGateReport
CIRegressionExecutor
BaselineLoader
RegressionReportWriter
```

The basic flow is:

```text
Baseline
   ↓
Run regression cases
   ↓
Evaluate results
   ↓
Compare against baseline
   ↓
Quality Gate
   ↓
Pass / Fail
```

---

# 👁️ Observability

LLMOps Lab records operational information around model execution.

The tracking layer includes concepts such as:

```text
Run
Trace
Span
Event
```

Run metadata can include:

- run ID
- trace ID
- provider
- model
- latency
- prompt token count
- completion token count
- evaluation timing
- status
- errors
- generation metadata

The run logger stores structured records under:

```text
data/runs/runs.jsonl
```

This makes model behavior inspectable after execution instead of disappearing after a request completes.

---

# 📦 Experiment Tracking

The project includes experiment-tracking abstractions with a local tracker and an MLflow tracker.

MLflow integration is implemented as a tracking component rather than making MLflow mandatory for every local execution.

This allows experiments to record:

```text
Model
Prompt
Dataset
Metrics
Configuration
Artifacts
```

and compare experiments over time.

---

# 🗂️ Dataset Management

Datasets are treated as reusable first-class objects.

Core components:

```text
Dataset
DatasetExample
DatasetRegistry
DatasetStorage
```

Datasets can be used by:

- evaluation
- benchmarking
- regression testing
- prompt experiments
- future RAG evaluation

A typical dataset contains:

```text
Input
Expected Output
Metadata
Tags
```

This separation is important because evaluation logic should not have test cases hardcoded inside individual evaluators.

---

# 🖥️ Dashboard

The user-facing application is implemented with Streamlit.

Entry point:

```text
app/dashboard/main.py
```

Current navigation includes:

```text
Chat
RAG Chat
Dashboard
Runs
Evaluations
Agents
Routing
Red Team
```

The dashboard provides both user-facing interaction and operational visibility into the platform.

---

# 📁 Project Structure

```text
llmops-lab/
│
├── app/
│   ├── agent/              # Agent runtime and tools
│   ├── benchmark/          # Model benchmarking
│   ├── chat/               # Stateful normal chat
│   ├── core/               # Configuration and core utilities
│   ├── dashboard/          # Streamlit UI
│   ├── datasets/            # Dataset models, storage and registry
│   ├── evaluation/          # LLM evaluation framework
│   ├── experiments/         # Prompt experiments
│   ├── models/              # Providers, gateway, registry and routing
│   ├── rag/                 # RAG pipeline
│   ├── rag_chat/            # Persistent RAG conversations
│   ├── redteam/             # Adversarial testing
│   ├── regression/          # Regression testing and quality gates
│   └── tracking/             # Run/experiment tracking
│
├── data/
│   ├── runs/                # Runtime run logs
│   └── rag_chats/           # Persistent RAG conversations/documents
│
├── examples/                # Example scripts
├── tests/                   # Test suite
├── scripts/                 # Utility scripts
├── pyproject.toml
├── requirements.txt
└── README.md
```

---

# 🧰 Technology Stack

| Technology | Role |
|---|---|
| **Python** | Application and platform implementation |
| **Ollama** | Local LLM inference |
| **Qwen3 4B** | Local generation model |
| **Llama 3.2 3B** | Local generation model |
| **Sentence Transformers** | Embeddings, semantic evaluation and reranking |
| **BGE Small EN v1.5** | RAG embedding model |
| **MS MARCO MiniLM L6 v2** | RAG CrossEncoder reranker |
| **Streamlit** | User-facing web dashboard |
| **scikit-learn / numerical tooling** | Evaluation and supporting ML functionality where used |
| **MLflow** | Experiment tracking integration |
| **Pytest** | Automated testing |
| **pypdf** | PDF text extraction |
| **python-docx** | DOCX ingestion |

---

# 🧠 Key Engineering Decisions

## Why a Model Gateway?

Without a gateway, every feature would need to understand provider-specific APIs.

Instead:

```text
Chat ────────┐
RAG ─────────┤
Evaluation ──┤
Agents ──────┤
Red Team ────┘
       ↓
ModelGateway
       ↓
Provider
```

This creates one model interaction boundary.

---

## Why a Provider Abstraction?

Provider-specific implementation details stay inside provider adapters.

The rest of the platform works against:

```text
ModelProvider
```

rather than directly against Ollama.

This makes future provider additions less invasive.

---

## Why Hybrid Retrieval?

Dense retrieval and BM25 solve different problems.

```text
Dense → semantic meaning
BM25  → lexical/exact matching
```

Combining them improves candidate coverage compared with relying on only one retrieval mechanism.

---

## Why RRF?

Dense and BM25 scores are not necessarily directly comparable.

RRF combines their **rankings**, avoiding the need to normalize unrelated score distributions.

---

## Why CrossEncoder Reranking?

Retrieval should efficiently find candidates.

Reranking can then spend more computation on a much smaller candidate set.

```text
Fast candidate retrieval
        ↓
More expensive relevance scoring
        ↓
High-quality context
```

---

## Why CPU for embeddings and reranking?

Local LLM inference is the most GPU-sensitive component on the current development environment.

Running the Sentence Transformer embedding and CrossEncoder models on CPU keeps GPU resources available for Ollama.

---

## Why an in-memory vector store?

The current project prioritizes a simple, inspectable local implementation.

An in-memory store avoids introducing an external infrastructure dependency while the retrieval pipeline is being developed and evaluated.

A persistent/vector-database backend can be added later behind the vector-store abstraction.

---

## Why separate evaluation from generation?

A model producing an answer does not automatically tell us whether that answer is good.

The platform therefore separates:

```text
Generation
    ↓
Evaluation
    ↓
Metrics
    ↓
Regression / Benchmarking
```

This makes quality measurable and repeatable.

---

# 🚀 Getting Started

## Prerequisites

Install:

- Python
- Git
- Ollama

Then create a virtual environment.

### Windows

```powershell
python -m venv .venv
.venv\Scripts\activate
```

### Install dependencies

```powershell
pip install -r requirements.txt
```

---

# 🦙 Ollama Setup

Start Ollama:

```powershell
ollama serve
```

Pull the local models:

```powershell
ollama pull qwen3:4b
ollama pull llama3.2:3b
```

Verify:

```powershell
ollama list
```

---

# ▶️ Run the Dashboard

From the repository root:

```powershell
python -m streamlit run app\dashboard\main.py
```

Then open:

```text
http://localhost:8501
```

---

# 🧪 Run Tests

Run the complete suite:

```powershell
pytest
```

Run a specific subsystem:

```powershell
pytest tests/test_rag_service.py -q
```

Run RAG chat tests:

```powershell
pytest tests/test_rag_chat_service.py -q
```

Run integration tests:

```powershell
pytest -m integration
```

---

# 🔬 Example: Model Gateway

```python
from app.models.gateway import ModelGateway

gateway = ModelGateway()

result = gateway.generate(
    prompt="Explain retrieval augmented generation.",
    model="qwen3:4b",
    provider="ollama",
)

print(result.text)
```

---

# 🤖 Example: Agent

```python
from app.agent import (
    AgentConfig,
    AgentExecutor,
    AgentPlanner,
    AgentResponseParser,
    AgentRuntime,
    CalculatorTool,
    ToolRegistry,
)
from app.models.gateway import ModelGateway

gateway = ModelGateway()

registry = ToolRegistry()
registry.register(CalculatorTool())

executor = AgentExecutor(tool_registry=registry)

planner = AgentPlanner(
    gateway=gateway,
    model="qwen3:4b",
    provider="ollama",
)

parser = AgentResponseParser()

runtime = AgentRuntime(
    planner=planner,
    parser=parser,
    executor=executor,
    config=AgentConfig(max_steps=4),
)

result = runtime.run("What is 25 * 16?")

print(result)
```

---

# 🧩 Extensibility

The architecture is designed around interfaces and registries.

### Add a provider

Implement:

```text
ModelProvider
```

and register the provider with the model layer.

### Add an evaluator

Implement the evaluator abstraction and return the platform's metric/result representation.

### Add a tool

Implement the tool interface and register it with:

```text
ToolRegistry
```

### Add a vector store

Implement the vector-store abstraction under:

```text
app/rag/vectorstore/
```

This allows the retrieval pipeline to remain independent from the storage implementation.

---

# ⚠️ Current Limitations

This is an engineering/portfolio implementation and is not presented as a production-scale deployment.

Current limitations include:

1. **Ollama is the implemented LLM provider.**
2. **Qwen3 4B and Llama 3.2 3B are the current local models used by the routing configuration.**
3. **RAG uses an in-memory vector store.**
4. **RAG conversations currently support one attached document per conversation.**
5. **Embedding and CrossEncoder reranking currently run on CPU.**
6. **Streamlit is currently the user-facing UI.**
7. **Local model quality and latency depend heavily on available hardware and model size.**
8. **RAG quality depends on document extraction, chunking, retrieval, reranking, prompt construction, and generation quality; evaluation is therefore an important next layer of the project.**

---

# 🗺️ Roadmap

The project is being developed incrementally.

Planned extensions may include:

- [ ] Dedicated RAG evaluation datasets
- [ ] Retrieval metrics such as Recall@K, Precision@K and MRR
- [ ] RAG answer-quality evaluation
- [ ] Groundedness/faithfulness evaluation
- [ ] Multi-model RAG benchmarking
- [ ] Additional LLM provider adapters
- [ ] Persistent production vector database backend
- [ ] More advanced caching
- [ ] Cost/performance tracking for remote providers
- [ ] Expanded dashboard analytics
- [ ] Production API deployment
- [ ] Larger-scale evaluation and distributed execution

---

# 📌 Project Philosophy

LLMOps Lab is built around several principles:

### Local-first

Use locally runnable open models and components where practical.

### Modular

Keep model access, RAG, evaluation, agents, red teaming, regression testing, and tracking independently testable.

### Provider-agnostic

Application components depend on abstractions rather than directly on provider-specific APIs.

### Evaluation-driven

Treat model quality as something that should be measured, compared, and regression-tested.

### Observable

Record enough execution metadata to understand what happened during a model run.

### Security-aware

Treat prompt injection, jailbreaks, tool authorization, and adversarial behavior as engineering concerns.

### Reproducible

Use datasets, baselines, experiment records, and structured evaluation results to make changes measurable.

---

# 📄 License

Add the project's chosen license here.

---

## Status

**Active development**

The current implementation focuses on a complete local LLMOps workflow:

```text
Models
  ↓
Gateway
  ↓
Routing
  ↓
Chat / RAG / Agents
  ↓
Evaluation
  ↓
Benchmarking
  ↓
Red Teaming
  ↓
Regression Testing
  ↓
Observability
  ↓
Experiment Tracking
```

The next major implementation layer is **RAG evaluation**, where retrieval quality and generated-answer quality will be measured systematically rather than judged only through manual examples.

## FastAPI local API

Start the API on loopback from the repository root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.api.main:app --host 127.0.0.1 --port 8000
```

Swagger is available at `http://127.0.0.1:8000/docs`. Current API groups under
`/api/v1` include health/readiness, models, routing, Chat, RAG Chat, agents,
deterministic evaluations, bounded jobs/SSE events, datasets, and
run/trace/metrics inspection. Jobs and SSE events are process-local in the
default local backend; durable mode persists them in PostgreSQL.

Set `LLMOPS_EXECUTION_MODE=api` and optionally `LLMOPS_API_BASE_URL` to use the
API-backed Chat adapter. It fails visibly when the API is unavailable and does
not fall back to embedded inference. Use `LLMOPS_EXECUTION_MODE=embedded` for
the existing local-service mode. Native provider streaming is available only
through the API streaming endpoints.
## Persistence backend

File-backed persistence remains the default. PostgreSQL mode persists chat conversations/messages, RAG conversation metadata/history, datasets/cases, run metadata and Phase 4D jobs/events/idempotency. It uses SQLAlchemy 2.x and Alembic; embeddings/vector retrieval remain outside PostgreSQL.

```powershell
Copy-Item .env.example .env
docker compose -f docker-compose.postgres.yml up -d
alembic upgrade head
$env:LLMOPS_PERSISTENCE_BACKEND = "postgresql"
\.venv\Scripts\python.exe -m uvicorn app.api.main:app --host 127.0.0.1 --port 8000
```

PostgreSQL mode fails readiness when its configured database is unavailable; it does not silently switch to file storage. Stop without deleting the named volume with `docker compose -f docker-compose.postgres.yml stop`. Preview non-destructive dataset imports with `\.venv\Scripts\python.exe scripts\migrate_file_storage.py`; execute only with `--execute`.

### Phase 4B persistent vector retrieval

```powershell
docker compose -f docker-compose.qdrant.yml up -d
$env:LLMOPS_VECTOR_BACKEND = "qdrant"
$env:LLMOPS_QDRANT_URL = "http://127.0.0.1:6333"
alembic upgrade head
```

Qdrant `v1.13.2` uses the named `llmops-qdrant-data` volume and binds only to
loopback. The compatible client is constrained to `qdrant-client>=1.13,<1.14`.
Persistent ingestion records SHA-256 document/chunk hashes and embedding
compatibility metadata in PostgreSQL, reuses unchanged compatible embeddings,
and removes stale vectors on replacement/deletion. BM25, RRF and reranking stay
in the application pipeline. API-backed RAG Chat uploads and queries through
FastAPI when `LLMOPS_EXECUTION_MODE=api`; it does not create a second local
index. Integration tests use an isolated database and do not reset existing
development data or volumes.

### Phase 4C distributed coordination

Phase 4C adds an explicit coordination backend. The default `local` backend
keeps development and tests independent of Redis. Select Redis only when the
service is running:

```powershell
docker compose -f docker-compose.redis.yml up -d
$env:LLMOPS_COORDINATION_BACKEND = "redis"
$env:LLMOPS_REDIS_URL = "redis://127.0.0.1:6379/0"
\.venv\Scripts\python.exe -m uvicorn app.api.main:app --host 127.0.0.1 --port 8000
```

The service binds to loopback and stores append-only data in the named
`llmops-redis-data` volume. Check health with
`docker compose -f docker-compose.redis.yml ps` or
`docker compose -f docker-compose.redis.yml exec redis redis-cli ping`.
Stop without deleting data with `docker compose -f docker-compose.redis.yml stop`.

Redis mode shares atomic provider rate windows, leased inference permits and
provider cooldowns. Redis outages fail closed for those coordination-critical
operations and readiness reports `coordination_ready=false`; there is no
silent local fallback. Cache behavior is independently configured: the
default cache policy is explicit compute-through after a Redis cache outage,
because a missed cache is safe while bypassing a quota or concurrency limit is
not. Embedding and retrieval cache keys include compatibility, document and
configuration identity. Document replacement/deletion invalidates dependent
retrieval entries. This phase does not make jobs durable or establish an
atomic PostgreSQL/Qdrant transaction.

### Phase 4D durable jobs and workers

Durable execution is selected explicitly with `LLMOPS_JOB_BACKEND=postgresql`.
Apply migrations before starting the API or worker:

```powershell
$env:LLMOPS_PERSISTENCE_BACKEND = "postgresql"
$env:LLMOPS_JOB_BACKEND = "postgresql"
$env:LLMOPS_DATABASE_URL = "postgresql+psycopg://llmops:<development-password>@127.0.0.1:5432/llmops"
\.venv\Scripts\python.exe -m alembic upgrade head
\.venv\Scripts\python.exe -m uvicorn app.api.main:app --host 127.0.0.1 --port 8000
```

Run one or more independent workers in separate PowerShell terminals:

```powershell
$env:LLMOPS_JOB_BACKEND = "postgresql"
\.venv\Scripts\python.exe -m app.worker --worker-id worker-1 --concurrency 1
```

Use `--once` for a bounded smoke test. PostgreSQL is authoritative for job
state, attempts, events, idempotency, ownership and recovery. Workers claim
with short `FOR UPDATE SKIP LOCKED` transactions, commit the claim, execute
outside the transaction, renew leases and publish results only with a matching
worker token and ownership generation. Redis continues to enforce shared
provider quotas, inference permits and cooldowns.

The durable operation registry accepts only validated JSON payloads for the
existing evaluation, benchmark, RAG benchmark/evaluation, calibration,
experiment, regression, red-team and agent operation families. It never
deserializes Python callables or executable module names. Equivalent scoped
idempotency keys reuse a durable job; conflicting payloads return HTTP 409.
Cancellation is persistent and cooperative. Queued jobs cancel immediately;
running provider calls are not falsely reported as terminated. Expired leases
are recovered according to attempt limits, but provider-side exactly-once
execution is not claimed. Full domain result persistence and cross-store
PostgreSQL/Qdrant repair remain Phase 4E scope.

### Phase 4E verified foundations

Use `GET /api/v1/models?refresh=true` or `POST /api/v1/models/refresh` for
bounded, read-only Ollama discovery. Installed identifiers, size, digest,
parameter size, quantization and optional loaded-runtime status are exposed;
new models remain disabled until configured. Groq/OpenRouter stay free-only
gated and no live hosted eligibility is claimed.

Apply PostgreSQL revisions with
`\.venv\Scripts\python.exe -m alembic upgrade head`. Phase 4E adds durable
traces/spans/events, controlled local artifacts, agent trajectory steps,
identity-bound case checkpoints and normalized operation results.
`LLMOPS_DASHBOARD_MODE=api` enables the interactive Agents workspace through
FastAPI; `embedded` preserves local mode and API failures do not silently
reroute to embedded inference. Vector repair is dry-run by default and needs
exact document-scope confirmation. Deterministic checkpoint: **1104 passed,
17 deselected, 2 warnings**.

Closure A runner persistence adds `operation_result_cases`, shared checkpoint
identity across suitable evaluation/benchmark/experiment/regression/red-team
paths, owner-fenced worker publication and bounded result APIs:
`GET /api/v1/results`, `GET /api/v1/results/{result_id}` and
`GET /api/v1/jobs/{job_id}/results`. An isolated PostgreSQL verifier recovered
a benchmark after forced worker termination and reused the committed case.
The current deterministic result is **1109 passed, 17 deselected, 2 warnings**;
provider interruption and exactly-once external inference remain explicitly
unsupported.

## Windows local infrastructure profile

The repository uses the ignored `.env` as the shared configuration source for
FastAPI, durable workers, Streamlit and Alembic. PowerShell environment
variables still take precedence, so remove stale `LLMOPS_DATABASE_URL` or
backend overrides from a terminal when testing the shared profile.

First-time setup and explicit migration:

```powershell
.\scripts\setup.ps1 -FullInfrastructure -ApplyMigrations
```

Daily startup, status and safe application shutdown:

```powershell
.\scripts\start.ps1
.\scripts\status.ps1
.\scripts\stop.ps1
```

`start.ps1` combines the PostgreSQL, Qdrant and Redis Compose files under the
existing `llmops-lab` project, waits for infrastructure and the independent
worker, starts FastAPI and Streamlit in API mode, and is safe to rerun. Use
`.\scripts\stop.ps1 -Infrastructure` only when those three LLMOps services
should also stop; named volumes are preserved and Graph RAG containers are not
addressed.

If PostgreSQL reports authentication failure, inspect the running container's
configured role/database and rerun setup; the script synchronizes only the
ignored local database URL from the existing container configuration and never
resets the role password:

```powershell
.\scripts\setup.ps1 -FullInfrastructure -ApplyMigrations
.\scripts\status.ps1
```

Hosted keys are reported only as `PRESENT` or `MISSING`. Their presence does
not establish free eligibility, and the startup workflow makes no hosted
inference request.

### Hosted free-tier verification

Set `OPENROUTER_FREE_ELIGIBILITY_VERIFIED=true` only after the authenticated
OpenRouter key endpoint confirms the account free tier and current free-model
counter. Keep `GROQ_FREE_ELIGIBILITY_VERIFIED=false` until the account-specific
Groq Console Limits page confirms the organization limits. The application
rejects Groq models when that flag is false and rejects OpenRouter models that
are not `openrouter/free` or a `:free` variant.

The 2026-12-25 verification authenticated both keys, but only OpenRouter had
programmatic free-tier evidence. OpenRouter live generation, API chat and
native streaming were verified with small prompts; no Groq inference, paid
fallback, billing or credit purchase occurred. Free quotas are time-varying and
must be rechecked before future live tests.

### Phase 4E current checkpoint

Closures C-F are implemented on top of the existing durable job, PostgreSQL,
Qdrant, Redis and FastAPI boundaries. Durable agents persist safe step
snapshots, recover compatible work without replaying completed deterministic
tools, and expose historical trajectories. The dashboard uses shared API-mode
clients for models, routing, runs, jobs and agent history. Consistency controls
include PostgreSQL row locking, owner-fenced publication, scoped vector repair,
and artifact reconciliation. See [PHASE4E_ACCEPTANCE.md](PHASE4E_ACCEPTANCE.md)
and [PHASE4E_DASHBOARD_ACCEPTANCE.md](PHASE4E_DASHBOARD_ACCEPTANCE.md).

Latest deterministic evidence is `1121 passed, 17 deselected, 2 warnings in
109.69s`. Isolated PostgreSQL agent crash/recovery and no-duplicate-tool-step
verification also passed. Groq entitlement, Ollama GPU inference, browser-level regression and
cross-store atomicity remain documented limitations. Phase 5 has not started.

## Phase 5/6 security and operations

Protected API mode requires `alembic upgrade head`, a random `LLMOPS_AUTH_JWT_SECRET` of at least 32 characters and an explicit first-user call to `/api/v1/auth/bootstrap`. Legacy unowned private records are not automatically assigned to a tenant. See [SECURITY.md](SECURITY.md), [DEPLOYMENT.md](DEPLOYMENT.md) and [DISASTER_RECOVERY.md](DISASTER_RECOVERY.md).

Validate the isolated deployment with `docker compose -f docker-compose.phase5-6.yml config`. Python and browser tools remain disabled without a credible isolated backend.
\n+The 2026-12-26 Phase 5/6 continuation is conditional. RAG object access and local/durable job ownership now have focused two-tenant SQLite evidence, and operation-result ownership has forward migration 0009. Docker Desktop's Linux engine was unavailable for PostgreSQL/Qdrant/Redis, Compose, observability and restore verification; see PHASE5_6_ACCEPTANCE.md.
## Phase 5/6 CI and isolated deployment checkpoint

The CI dependency gate no longer installs Python standard-library modules and
the Compose validation job supplies synthetic values for required interpolation
variables. Local verification built the API, worker and dashboard images from a
clean Python 3.14 container install using CPU-only PyTorch, then exercised an
isolated PostgreSQL/Qdrant/Redis/Streamlit deployment. See
[`DEPLOYMENT.md`](./DEPLOYMENT.md) and [`DISASTER_RECOVERY.md`](./DISASTER_RECOVERY.md)
for commands and evidence. This does not close the remaining repository-wide
tenant matrix or hosted CI acceptance.
