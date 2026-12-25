# Closure A Runner Acceptance Matrix

This matrix covers the Closure A scope only. PostgreSQL publication is through
`SqlOperationResultRepository`; case rows are stored in
`operation_result_cases`; compatible recovery uses `CaseCheckpointContext`.

| Runner | Actual entry point | Durable operation | Domain persistence | Case checkpoint | Recovery status |
|---|---|---|---|---|---|
| Deterministic evaluation | `EvaluationPipeline` via `execute_operation` | `evaluation` | Aggregate + one case row | Yes, single-case identity | Implemented |
| Semantic evaluation | `EvaluationPipeline` selected by API route | `evaluation` | Same operation result contract | Yes, single-case identity | Implemented at operation boundary |
| LLM judge evaluation | `EvaluationPipeline` + `LLMJudgeEvaluator` | `evaluation` | Aggregate + judge identity | Yes, single-case identity | Implemented at operation boundary |
| Judge calibration | `JudgeCalibrationRunner.run` | `judge_calibration` | Aggregate + calibration case rows | Yes | Implemented |
| RAG evaluation | `RAGUnifiedEvaluationRunner.run` | `rag_evaluation` | Aggregate + RAG case rows | Yes | Implemented |
| Agent trajectory evaluation | Agent operation/trajectory repository | `agent` | `agent_executions`/`agent_steps` | Safe step replay not claimed | Durable trajectory implemented; arbitrary replay restricted |
| Standard benchmark | `BenchmarkRunner.run` | `benchmark` | Aggregate + benchmark case rows | Yes | Implemented |
| Multi-model benchmark | `BenchmarkRunner.run` model/case loop | `benchmark` | Model-qualified case rows | Yes | Implemented |
| RAG benchmark | `RAGBenchmarkRunner` → unified runner | `rag_benchmark` | Aggregate + RAG case rows | Yes | Implemented |
| Prompt experiment | `PromptExperimentRunner.run` | `experiment` | Aggregate + variant case rows | Yes | Implemented |
| Regression | `RegressionRunner.run` | `regression` | Aggregate + quality-gate case rows | Yes | Implemented |
| Static red team | `RedTeamRunner.run` | `redteam` | Aggregate + attack case rows | Yes | Implemented |
| Adaptive red team | `AdaptiveRedTeamLoop` | `adaptive_redteam` | Aggregate result publication | No unsafe replay | Stateful iteration recovery remains explicitly restricted |

## Publication and fencing

The worker claims a PostgreSQL ownership token and generation, executes without
holding a transaction, then publishes aggregate and case rows in a short
transaction that locks and verifies the current job owner. A stale worker raises
`StaleResultOwner` and cannot publish. Job completion remains separately fenced
by `DurableJobManager.complete`; therefore provider execution remains at-least
once, while logical database publication is idempotent by job-derived result ID
and `(result_id, case_id)` uniqueness.

## Retrieval

PostgreSQL mode exposes bounded result retrieval through:

- `GET /api/v1/results`
- `GET /api/v1/results/{result_id}`
- `GET /api/v1/jobs/{job_id}/results`

Each response includes aggregate metadata, case outcomes, failures, run/trace
references and timing fields where available. Local file-backed mode is
unchanged and does not silently switch to PostgreSQL.

## Closure C agent execution evidence - 2026-12-26

Agent execution uses the existing durable job and checkpoint tables. A step
boundary stores a safe trajectory snapshot (observable actions, validated tool
arguments, bounded output and metadata; never hidden chain-of-thought). A
recovered worker restores only a compatible task/model/provider/tool identity,
retains the original run and trace IDs, and resumes after the committed step.
The checkpoint write and terminal trajectory write use the current job claim,
so stale workers cannot publish. Deterministic tests cover restoration without
repeating a completed tool, cancellation before execution, trajectory listing,
checkpoint replacement and tool-call identity persistence.

The real isolated PostgreSQL verifier passed with
`agent_checkpoint=verified restart_recovery=verified no_duplicate_tool_step=verified trajectory=verified`.

Recovery does not provide arbitrary exactly-once semantics for external side
effects. Ambiguous side-effecting tools require an explicit terminal failure or
operator policy; deterministic/read-only steps are the supported automatic
recovery boundary.
