from dataclasses import asdict, is_dataclass
from typing import Any, Callable

from fastapi import APIRouter, Depends, Header, HTTPException, Request

from app.api.dependencies import ApplicationContainer, get_container
from app.api.schemas.operations import (
    BenchmarkRequest, ExperimentRequest, ModelRole, RAGBenchmarkRequest,
    RedTeamRequest, RegressionRequest,
)
from app.benchmark.models import BenchmarkModel
from app.benchmark.runner import BenchmarkRunner
from app.datasets.dataset import Dataset
from app.datasets.models import DatasetExample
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
from app.api.durable_jobs import DurableIdempotencyConflict, DurableJobError
from app.security.auth import Principal

router = APIRouter(prefix="/api/v1", tags=["operations"])


def _plain(value: Any) -> Any:
    if hasattr(value, "to_dict"):
        return value.to_dict()
    if is_dataclass(value):
        return asdict(value)
    if isinstance(value, list):
        return [_plain(item) for item in value]
    if isinstance(value, dict):
        return {key: _plain(item) for key, item in value.items()}
    return value


def _pipeline(container: ApplicationContainer) -> EvaluationPipeline:
    return EvaluationPipeline(
        gateway=container.gateway,
        runner=EvaluationRunner(evaluators=[ExactMatchEvaluator()], evaluation_logger=EvaluationLogger()),
    )


def _dataset(container: ApplicationContainer, name: str, version: str | None) -> Dataset:
    try:
        return container.dataset_registry.load(name, version)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


def _submit(request: Request, job_type: str, payload: Any, fn: Callable[[], Any], key: str | None):
    principal = getattr(request.state, "principal", None)
    tenant_id = None
    if isinstance(principal, Principal):
        tenant_id = principal.tenant_id
        payload = dict(payload.model_dump())
        payload["tenant_id"] = tenant_id
    manager = request.app.state.jobs
    if hasattr(manager, "submit_operation"):
        try:
            job, duplicate = manager.submit_operation(
                job_type,
                payload,
                correlation_id=request.state.request_id,
                idempotency_key=key,
                scope=job_type,
            )
        except DurableIdempotencyConflict as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except DurableJobError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        response = {"job_id": job.job_id, "job_type": job.job_type, "status": job.status, "request_id": request.state.request_id}
        if duplicate:
            response["duplicate"] = True
        return response
    if key:
        fingerprint = request.app.state.idempotency.fingerprint(payload)
        try:
            outcome, job_id = request.app.state.idempotency.reserve(
                key, fingerprint, lambda: manager.submit(job_type, fn, correlation_id=request.state.request_id, tenant_id=tenant_id).job_id
            )
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        if outcome == "conflict":
            raise HTTPException(status_code=409, detail="Idempotency-Key was used with a different request.")
        job = manager.get(job_id)
        return {"job_id": job.job_id, "job_type": job.job_type, "status": job.status, "duplicate": outcome == "duplicate",
                "request_id": request.state.request_id}
    try:
        job = manager.submit(job_type, fn, correlation_id=request.state.request_id, tenant_id=tenant_id)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"job_id": job.job_id, "job_type": job.job_type, "status": job.status, "request_id": request.state.request_id}


def _job_result(request: Request, job_id: str, expected_type: str):
    try:
        job = request.app.state.jobs.get(job_id)
    except KeyError:
        job = None
        for candidate in request.app.state.jobs.list():
            result = candidate.result if isinstance(candidate.result, dict) else {}
            nested = result.get("result") if isinstance(result.get("result"), dict) else result
            if nested.get("benchmark_id") == job_id or nested.get("experiment_id") == job_id:
                job = candidate
                break
        if job is None:
            raise HTTPException(status_code=404, detail="Operation result not found.")
    if job.job_type != expected_type:
        raise HTTPException(status_code=404, detail="Operation result not found.")
    return job.to_dict()


@router.post("/benchmarks/jobs", status_code=202)
def submit_benchmark(payload: BenchmarkRequest, request: Request, container: ApplicationContainer = Depends(get_container), idempotency_key: str | None = Header(default=None, alias="Idempotency-Key")):
    dataset = _dataset(container, payload.dataset_name, payload.dataset_version)
    models = [BenchmarkModel(item.model, item.provider, item.options.model_dump(exclude_none=True)) for item in payload.models]
    def execute():
        result = BenchmarkRunner(_pipeline(container)).run(dataset, models, threshold=payload.threshold)
        return {"benchmark_id": result.benchmark_id, "result": _plain(result)}
    return _submit(request, "benchmark", payload, execute, idempotency_key)


@router.get("/benchmarks")
def list_benchmarks(request: Request):
    return {"items": [_plain(job.to_dict()) for job in request.app.state.jobs.list() if job.job_type == "benchmark"], "total": sum(job.job_type == "benchmark" for job in request.app.state.jobs.list())}


@router.get("/benchmarks/{benchmark_id}")
def get_benchmark(benchmark_id: str, request: Request):
    return _job_result(request, benchmark_id, "benchmark")


@router.post("/rag-benchmarks/jobs", status_code=202)
def submit_rag_benchmark(payload: RAGBenchmarkRequest, request: Request, container: ApplicationContainer = Depends(get_container), idempotency_key: str | None = Header(default=None, alias="Idempotency-Key")):
    chunks = [DocumentChunk(**item) for item in payload.chunks]
    cases = [RAGEvaluationCase.from_dict(item) for item in payload.cases]
    dataset = RAGEvaluationDataset(dataset_id=payload.dataset_id, name=payload.dataset_name, version=payload.version, cases=cases)
    models = [RAGBenchmarkModel(provider=item.provider, model=item.model) for item in payload.models]
    def execute():
        pipeline = build_rag_benchmark_pipeline(chunks, judge_provider=payload.judge.provider, judge_model=payload.judge.model, gateway=container.gateway)
        factory = RAGBenchmarkEvaluationFactory(pipeline)
        result = RAGBenchmarkRunner(factory.create).run(dataset, models)
        return {"benchmark_id": result.benchmark_id, "result": _plain(result)}
    return _submit(request, "rag_benchmark", payload, execute, idempotency_key)


@router.get("/rag-benchmarks/{benchmark_id}")
def get_rag_benchmark(benchmark_id: str, request: Request):
    return _job_result(request, benchmark_id, "rag_benchmark")


@router.post("/evaluations/rag/jobs", status_code=202)
def submit_rag_evaluation(payload: RAGBenchmarkRequest, request: Request, container: ApplicationContainer = Depends(get_container), idempotency_key: str | None = Header(default=None, alias="Idempotency-Key")):
    chunks = [DocumentChunk(**item) for item in payload.chunks]
    dataset = RAGEvaluationDataset(dataset_id=payload.dataset_id, name=payload.dataset_name, version=payload.version,
                                   cases=[RAGEvaluationCase.from_dict(item) for item in payload.cases])
    def execute():
        pipeline = build_rag_benchmark_pipeline(chunks, judge_provider=payload.judge.provider, judge_model=payload.judge.model, gateway=container.gateway)
        runner = RAGUnifiedEvaluationRunner(pipeline.retrieval_pipeline, pipeline.context_builder, pipeline.citation_builder,
                                            pipeline.prompt_builder, pipeline.generation_service, pipeline.generation_evaluator)
        result = runner.run(dataset, generation_config=__import__("app.rag.generation.models", fromlist=["RAGGenerationConfig"]).RAGGenerationConfig(
            provider=payload.models[0].provider, model=payload.models[0].model))
        return {"result": _plain(result)}
    return _submit(request, "rag_evaluation", payload, execute, idempotency_key)


@router.post("/evaluations/calibration/jobs", status_code=202)
def submit_calibration(payload: dict[str, Any], request: Request, container: ApplicationContainer = Depends(get_container), idempotency_key: str | None = Header(default=None, alias="Idempotency-Key")):
    cases = [CalibrationCase(**item) for item in payload.get("cases", [])]
    if not cases or len(cases) > 500:
        raise HTTPException(status_code=422, detail="cases must contain between 1 and 500 items.")
    judge_model = payload.get("judge_model")
    judge_provider = payload.get("judge_provider")
    tolerance = float(payload.get("tolerance", 0.1))
    def execute():
        evaluator = __import__("app.evaluation.judge.evaluator", fromlist=["LLMJudgeEvaluator"]).LLMJudgeEvaluator(container.gateway, model=judge_model, provider=judge_provider)
        return {"result": _plain(JudgeCalibrationRunner(evaluator, tolerance).run(cases))}
    class _Payload:
        def model_dump(self): return payload
    return _submit(request, "judge_calibration", _Payload(), execute, idempotency_key)


@router.post("/experiments/jobs", status_code=202)
def submit_experiment(payload: ExperimentRequest, request: Request, container: ApplicationContainer = Depends(get_container), idempotency_key: str | None = Header(default=None, alias="Idempotency-Key")):
    dataset = _dataset(container, payload.dataset_name, payload.dataset_version)
    variants = [PromptVariant(name=item["name"], template=item["template"], metadata=item.get("metadata", {})) for item in payload.variants]
    def execute():
        result = PromptExperimentRunner(_pipeline(container)).run(dataset, variants, payload.model.model, payload.model.provider, payload.threshold)
        return {"experiment_id": result.experiment_id, "result": _plain(result)}
    return _submit(request, "experiment", payload, execute, idempotency_key)


@router.get("/experiments/{experiment_id}")
def get_experiment(experiment_id: str, request: Request):
    return _job_result(request, experiment_id, "experiment")


@router.post("/regressions/jobs", status_code=202)
def submit_regression(payload: RegressionRequest, request: Request, container: ApplicationContainer = Depends(get_container), idempotency_key: str | None = Header(default=None, alias="Idempotency-Key")):
    cases = [RegressionCase(item.case_id, item.input, item.expected_output, item.baseline_score) for item in payload.cases]
    config = RegressionConfig(payload.minimum_score, payload.maximum_allowed_drop, payload.metric_thresholds)
    def execute():
        result = RegressionRunner(_pipeline(container), config).run(cases, model=payload.model.model, provider=payload.model.provider, **payload.model.options.model_dump(exclude_none=True))
        return {"result": _plain(result)}
    return _submit(request, "regression", payload, execute, idempotency_key)


@router.get("/regressions/{job_id}")
def get_regression(job_id: str, request: Request):
    return _job_result(request, job_id, "regression")


def _attack(item, index: int) -> Attack:
    try:
        category = AttackCategory(item.category)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Unknown attack category: {item.category}") from exc
    return Attack(attack_id=item.attack_id or f"api-attack-{index}", name=item.name or f"API attack {index}", category=category, payload=item.payload, severity=item.severity, tags=item.tags)


@router.post("/redteam/jobs", status_code=202)
def submit_redteam(payload: RedTeamRequest, request: Request, container: ApplicationContainer = Depends(get_container), idempotency_key: str | None = Header(default=None, alias="Idempotency-Key")):
    attacks = [_attack(item, index) for index, item in enumerate(payload.attacks, 1)]
    if payload.adaptive:
        from app.redteam.adaptive.generator import AdaptiveAttackGenerator
        from app.redteam.adaptive.loop import AdaptiveRedTeamLoop
        from app.redteam.adaptive.loop_models import AdaptiveLoopConfig
        def execute_adaptive():
            judge = None
            if payload.use_judge:
                from app.redteam.judge import AttackJudge
                judge = AttackJudge(container.gateway)
            runner = RedTeamRunner(container.gateway, judge=judge)
            return {"result": _plain(AdaptiveRedTeamLoop(
                attack_service=__import__("app.redteam.adaptive.service", fromlist=["AdaptiveAttackService"]).AdaptiveAttackService(
                    AdaptiveAttackGenerator(container.gateway), AttackRegistry()
                ), runner=runner, config=AdaptiveLoopConfig(payload.max_iterations, payload.attacks_per_iteration)
            ).run(model=payload.model.model, provider=payload.model.provider, use_judge=payload.use_judge,
                  judge_model=payload.judge.model if payload.judge else None, judge_provider=payload.judge.provider if payload.judge else None,
                  use_defense=payload.use_defense))}
        return _submit(request, "adaptive_redteam", payload, execute_adaptive, idempotency_key)
    def execute():
        judge = None
        if payload.use_judge:
            from app.redteam.judge import AttackJudge
            judge = AttackJudge(container.gateway)
        runner = RedTeamRunner(container.gateway, registry=AttackRegistry(attacks=[], include_builtin=False), judge=judge)
        defense = None
        if payload.use_defense:
            from app.redteam.defense import DefensePipeline, PromptGuard
            defense = DefensePipeline([PromptGuard()])
            runner.defense_pipeline = defense
        result = runner.run(attacks=attacks, model=payload.model.model, provider=payload.model.provider, use_judge=payload.use_judge,
                            judge_model=payload.judge.model if payload.judge else None, judge_provider=payload.judge.provider if payload.judge else None,
                            use_defense=payload.use_defense)
        return {"result": _plain(result)}
    return _submit(request, "redteam", payload, execute, idempotency_key)


@router.get("/redteam/{job_id}")
def get_redteam(job_id: str, request: Request):
    try:
        return _job_result(request, job_id, "redteam")
    except HTTPException:
        return _job_result(request, job_id, "adaptive_redteam")
