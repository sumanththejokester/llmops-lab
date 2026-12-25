"""Allowlisted durable operation reconstruction.

Workers receive validated JSON payloads and operation names only. They never
deserialize callables, modules or executable objects.
"""
from __future__ import annotations

from dataclasses import asdict, is_dataclass
from datetime import datetime
from typing import Any

from app.api.schemas.evaluation import EvaluationRequest
from app.api.schemas.operations import BenchmarkRequest, ExperimentRequest, RAGBenchmarkRequest, RedTeamRequest, RegressionRequest
from app.benchmark.models import BenchmarkModel
from app.benchmark.runner import BenchmarkRunner
from app.datasets.dataset import Dataset
from app.evaluation.deterministic import ExactMatchEvaluator
from app.evaluation.logger import EvaluationLogger
from app.evaluation.pipeline import EvaluationPipeline
from app.evaluation.runner import EvaluationRunner
from app.experiments.models import PromptVariant
from app.experiments.runner import PromptExperimentRunner
from app.regression.models import RegressionCase, RegressionConfig
from app.regression.runner import RegressionRunner
from app.redteam.models import Attack, AttackCategory
from app.redteam.registry import AttackRegistry
from app.redteam.runner import RedTeamRunner
from app.rag.models import DocumentChunk
from app.rag_benchmark.models import RAGBenchmarkModel
from app.rag_benchmark.pipeline import build_rag_benchmark_pipeline
from app.rag_benchmark.factory import RAGBenchmarkEvaluationFactory
from app.rag_benchmark.runner import RAGBenchmarkRunner
from app.rag_evaluation.models import RAGEvaluationCase, RAGEvaluationDataset
from app.rag_evaluation.unified_runner import RAGUnifiedEvaluationRunner
from app.evaluation.calibration.models import CalibrationCase
from app.evaluation.calibration.runner import JudgeCalibrationRunner
from app.persistence.checkpoints import CaseCheckpointContext


SUPPORTED_OPERATIONS = frozenset({
    "evaluation", "benchmark", "rag_benchmark", "rag_evaluation", "judge_calibration",
    "experiment", "regression", "redteam", "adaptive_redteam", "agent", "synthetic",
})


def _plain(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if hasattr(value, "to_dict"):
        return value.to_dict()
    if is_dataclass(value):
        return _plain(asdict(value))
    if isinstance(value, list):
        return [_plain(item) for item in value]
    if isinstance(value, dict):
        return {key: _plain(item) for key, item in value.items()}
    return value


def _pipeline(container):
    return EvaluationPipeline(
        gateway=container.gateway,
        runner=EvaluationRunner(evaluators=[ExactMatchEvaluator()], evaluation_logger=EvaluationLogger()),
    )


def execute_operation(operation_type: str, payload: dict[str, Any], container, progress=None, cancelled=None, *, checkpoint_repository=None, checkpoint_job_id: str | None = None, checkpoint_attempt_number: int = 1, claim=None) -> dict[str, Any]:
    if operation_type not in SUPPORTED_OPERATIONS:
        raise ValueError(f"Unsupported durable operation: {operation_type}")
    checkpoint_context = None
    if checkpoint_repository is not None and checkpoint_job_id:
        checkpoint_context = CaseCheckpointContext(
            checkpoint_repository, checkpoint_job_id, operation_type,
            checkpoint_attempt_number, cancelled=cancelled,
        )
    if operation_type == "synthetic":
        import time
        steps = int(payload.get("steps", 1))
        delay = float(payload.get("delay_seconds", 0))
        fail_at = payload.get("fail_at")
        for index in range(steps):
            if cancelled and cancelled():
                return {"cancelled": True, "completed_steps": index}
            if delay:
                time.sleep(delay)
            if progress:
                progress((index + 1) / steps, completed_steps=index + 1, total_steps=steps)
            if fail_at is not None and index + 1 == fail_at:
                raise RuntimeError("synthetic failure")
        return {"completed_steps": steps, "value": payload.get("value")}
    if operation_type == "evaluation":
        request = EvaluationRequest.model_validate(payload)
        case_id = str(payload.get("case_id") or "evaluation")
        identity = checkpoint_context.identity(payload=payload) if checkpoint_context else None
        if checkpoint_context and (cached := checkpoint_context.load(case_id, identity)) is not None:
            return cached
        pipeline = _pipeline(container)
        result = pipeline.run(input_text=request.input_text, expected_output=request.expected_output, model=request.model, provider=request.provider, threshold=request.threshold, **request.options)
        report = result.evaluation.report
        response = {"case_id": case_id, "evaluation_id": result.evaluation.evaluation_id, "passed": report.passed, "aggregate_score": report.aggregate_score, "run_id": result.evaluation.run_id, "trace_id": result.evaluation.trace_id}
        if checkpoint_context:
            checkpoint_context.save(case_id, identity, response)
        return response
    if operation_type == "benchmark":
        request = BenchmarkRequest.model_validate(payload)
        dataset = container.dataset_registry.load(request.dataset_name, request.dataset_version)
        models = [BenchmarkModel(item.model, item.provider, item.options.model_dump(exclude_none=True)) for item in request.models]
        result = BenchmarkRunner(_pipeline(container)).run(
            dataset, models, threshold=request.threshold,
            checkpoint_repository=checkpoint_repository,
            checkpoint_job_id=checkpoint_job_id,
            checkpoint_attempt_number=checkpoint_attempt_number,
            checkpoint_context=checkpoint_context,
            cancelled=cancelled,
        )
        return {"benchmark_id": result.benchmark_id, "result": _plain(result)}
    if operation_type in {"rag_benchmark", "rag_evaluation"}:
        request = RAGBenchmarkRequest.model_validate(payload)
        chunks = [DocumentChunk(**item) for item in request.chunks]
        cases = [RAGEvaluationCase.from_dict(item) for item in request.cases]
        dataset = RAGEvaluationDataset(dataset_id=request.dataset_id, name=request.dataset_name, version=request.version, cases=cases)
        pipeline = build_rag_benchmark_pipeline(chunks, judge_provider=request.judge.provider, judge_model=request.judge.model, gateway=container.gateway)
        if operation_type == "rag_benchmark":
            models = [RAGBenchmarkModel(provider=item.provider, model=item.model) for item in request.models]
            result = RAGBenchmarkRunner(RAGBenchmarkEvaluationFactory(pipeline).create).run(dataset, models, checkpoint_context=checkpoint_context, cancelled=cancelled)
            return {"benchmark_id": result.benchmark_id, "result": _plain(result)}
        from app.rag.generation.models import RAGGenerationConfig
        runner = RAGUnifiedEvaluationRunner(pipeline.retrieval_pipeline, pipeline.context_builder, pipeline.citation_builder, pipeline.prompt_builder, pipeline.generation_service, pipeline.generation_evaluator)
        result = runner.run(dataset, generation_config=RAGGenerationConfig(provider=request.models[0].provider, model=request.models[0].model), checkpoint_context=checkpoint_context, cancelled=cancelled)
        return {"result": _plain(result)}
    if operation_type == "judge_calibration":
        cases = [CalibrationCase(**item) for item in payload.get("cases", [])]
        evaluator = __import__("app.evaluation.judge.evaluator", fromlist=["LLMJudgeEvaluator"]).LLMJudgeEvaluator(container.gateway, model=payload.get("judge_model"), provider=payload.get("judge_provider"))
        return {"result": _plain(JudgeCalibrationRunner(evaluator, float(payload.get("tolerance", 0.1))).run(cases, checkpoint_context=checkpoint_context, cancelled=cancelled))}
    if operation_type == "experiment":
        request = ExperimentRequest.model_validate(payload)
        dataset = container.dataset_registry.load(request.dataset_name, request.dataset_version)
        variants = [PromptVariant(name=item["name"], template=item["template"], metadata=item.get("metadata", {})) for item in request.variants]
        result = PromptExperimentRunner(_pipeline(container)).run(dataset, variants, request.model.model, request.model.provider, request.threshold, checkpoint_context=checkpoint_context, cancelled=cancelled)
        return {"experiment_id": result.experiment_id, "result": _plain(result)}
    if operation_type == "regression":
        request = RegressionRequest.model_validate(payload)
        cases = [RegressionCase(item.case_id, item.input, item.expected_output, item.baseline_score) for item in request.cases]
        config = RegressionConfig(request.minimum_score, request.maximum_allowed_drop, request.metric_thresholds)
        result = RegressionRunner(_pipeline(container), config).run(cases, model=request.model.model, provider=request.model.provider, checkpoint_context=checkpoint_context, cancelled=cancelled, **request.model.options.model_dump(exclude_none=True))
        return {"result": _plain(result)}
    if operation_type in {"redteam", "adaptive_redteam"}:
        request = RedTeamRequest.model_validate(payload)
        attacks = [Attack(attack_id=item.attack_id or f"api-attack-{i}", name=item.name or f"API attack {i}", category=AttackCategory(item.category), payload=item.payload, severity=item.severity, tags=item.tags) for i, item in enumerate(request.attacks, 1)]
        from app.redteam.judge import AttackJudge
        judge = AttackJudge(container.gateway) if request.use_judge else None
        runner = RedTeamRunner(container.gateway, registry=AttackRegistry(attacks=[], include_builtin=False), judge=judge)
        if request.adaptive:
            from app.redteam.adaptive.generator import AdaptiveAttackGenerator
            from app.redteam.adaptive.loop import AdaptiveRedTeamLoop
            from app.redteam.adaptive.loop_models import AdaptiveLoopConfig
            service = __import__("app.redteam.adaptive.service", fromlist=["AdaptiveAttackService"]).AdaptiveAttackService(AdaptiveAttackGenerator(container.gateway), AttackRegistry())
            return {"result": _plain(AdaptiveRedTeamLoop(service, runner, AdaptiveLoopConfig(request.max_iterations, request.attacks_per_iteration)).run(model=request.model.model, provider=request.model.provider, use_judge=request.use_judge, judge_model=request.judge.model if request.judge else None, judge_provider=request.judge.provider if request.judge else None, use_defense=request.use_defense))}
        result = runner.run(attacks=attacks, model=request.model.model, provider=request.model.provider, use_judge=request.use_judge, judge_model=request.judge.model if request.judge else None, judge_provider=request.judge.provider if request.judge else None, use_defense=request.use_defense, checkpoint_context=checkpoint_context, cancelled=cancelled)
        return {"result": _plain(result)}
    if operation_type == "agent":
        from app.api.routes.agents import AgentRunRequest
        from app.agent.runtime import AgentRuntime
        from uuid import uuid4
        request = AgentRunRequest.model_validate(payload)
        allowed = request.allowed_tools
        if allowed is not None and not set(allowed).issubset(set(container.agent_runtime.executor.tool_registry.list())):
            raise PermissionError("Requested tools are not enabled by server policy.")
        initial_state = None
        agent_run_id = str(uuid4())
        agent_trace_id = str(uuid4())
        checkpoint_identity = checkpoint_repository.identity({"task": request.task, "model": request.model, "provider": request.provider, "conversation_id": request.conversation_id, "options": request.options.model_dump(exclude_none=True), "tools": sorted(allowed or container.agent_runtime.executor.tool_registry.list())}) if checkpoint_repository is not None else None
        if checkpoint_repository is not None and checkpoint_job_id:
            checkpoint = checkpoint_repository.get_latest(checkpoint_job_id, "agent", "agent")
            if checkpoint is not None:
                if checkpoint.get("identity") != checkpoint_identity:
                    raise ValueError("Agent checkpoint is incompatible with the submitted configuration.")
                initial_state = checkpoint.get("state")
                agent_run_id = checkpoint.get("run_id")
                agent_trace_id = checkpoint.get("trace_id")
        def checkpoint_step(state):
            if checkpoint_repository is not None and checkpoint_job_id:
                checkpoint_repository.put_latest(
                    checkpoint_job_id, "agent", "agent",
                    {"task": request.task, "model": request.model, "provider": request.provider, "conversation_id": request.conversation_id, "options": request.options.model_dump(exclude_none=True), "tools": sorted(allowed or container.agent_runtime.executor.tool_registry.list())},
                    {"identity": checkpoint_identity, "state": AgentRuntime.snapshot(state), "run_id": agent_run_id, "trace_id": agent_trace_id},
                    checkpoint_attempt_number,
                    claim=claim,
                )
        result = container.agent_runtime.run(
            request.task, model=request.model, provider=request.provider,
            initial_state=initial_state, agent_run_id=agent_run_id,
            agent_trace_id=agent_trace_id, on_step=checkpoint_step,
            conversation_id=request.conversation_id,
            cancelled=cancelled,
            **request.options.model_dump(exclude_none=True),
        )
        return {"run_id": result.run_id, "trace_id": result.trace_id, "success": result.success, "output": result.output, "error": result.error, "model": result.model, "provider": result.provider, "steps": [_plain(step) for step in result.steps], "metadata": result.metadata}
    raise ValueError(f"Unsupported durable operation: {operation_type}")
