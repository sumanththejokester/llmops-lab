from fastapi import APIRouter, Depends, Header, HTTPException, Request

from app.api.dependencies import ApplicationContainer, get_container
from app.api.schemas.evaluation import EvaluationRequest, EvaluationResponse
from app.api.schemas.common import ExecutionMetadata
from app.evaluation.deterministic import ExactMatchEvaluator
from app.evaluation.logger import EvaluationLogger
from app.evaluation.pipeline import EvaluationPipeline
from app.evaluation.runner import EvaluationRunner
from app.evaluation.judge.evaluator import LLMJudgeEvaluator
from app.evaluation.semantic import EmbeddingSimilarityEvaluator
from app.evaluation.sentence_transformer import SentenceTransformerProvider
from app.api.durable_jobs import DurableIdempotencyConflict, DurableJobError
from app.security.auth import Principal

router = APIRouter(prefix="/api/v1/evaluations", tags=["evaluations"])


def _pipeline(container: ApplicationContainer, payload: EvaluationRequest | None = None) -> EvaluationPipeline:
    evaluators = [ExactMatchEvaluator()]
    if payload is not None and payload.evaluation_type == "semantic":
        evaluators = [EmbeddingSimilarityEvaluator(SentenceTransformerProvider())]
    if payload is not None and payload.evaluation_type == "judge":
        evaluators = [LLMJudgeEvaluator(container.gateway, model=payload.judge_model, provider=payload.judge_provider)]
    return EvaluationPipeline(
        gateway=container.gateway,
        runner=EvaluationRunner(
            evaluators=evaluators,
            evaluation_logger=EvaluationLogger(),
        ),
    )


@router.post("/run", response_model=EvaluationResponse)
def run_evaluation(
    payload: EvaluationRequest,
    request: Request,
    container: ApplicationContainer = Depends(get_container),
):
    result = _pipeline(container, payload).run(
        input_text=payload.input_text,
        expected_output=payload.expected_output,
        model=payload.model,
        provider=payload.provider,
        threshold=payload.threshold,
        **payload.options,
    )
    report = result.evaluation.report
    return EvaluationResponse(
        evaluation_id=result.evaluation.evaluation_id,
        passed=report.passed,
        aggregate_score=report.aggregate_score,
        metrics=[
            {"name": item.name, "score": item.score, "metadata": item.metadata}
            for item in report.results
        ],
        execution=ExecutionMetadata(
            request_id=getattr(request.state, "request_id", None),
            run_id=result.evaluation.run_id,
            trace_id=result.evaluation.trace_id,
            requested_model=payload.model,
            actual_model=result.generation.actual_model or result.generation.model,
            provider=result.generation.provider,
            latency_ms=result.generation.latency_ms,
            prompt_tokens=result.generation.prompt_tokens,
            completion_tokens=result.generation.completion_tokens,
            total_tokens=result.generation.total_tokens,
            finish_reason=result.generation.finish_reason,
            reasoning_tokens=result.generation.reasoning_tokens,
        ),
    )


@router.post("/jobs", status_code=202)
def submit_evaluation_job(
    payload: EvaluationRequest,
    request: Request,
    container: ApplicationContainer = Depends(get_container),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
):
    principal = getattr(request.state, "principal", None)
    job_payload = payload.model_dump()
    if isinstance(principal, Principal):
        job_payload["tenant_id"] = principal.tenant_id
    if hasattr(request.app.state.jobs, "submit_operation"):
        try:
            job, duplicate = request.app.state.jobs.submit_operation(
                "evaluation", job_payload, correlation_id=getattr(request.state, "request_id", None),
                idempotency_key=idempotency_key, scope="evaluation",
            )
        except DurableIdempotencyConflict as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except DurableJobError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        response = {"job_id": job.job_id, "job_type": job.job_type, "status": job.status, "request_id": getattr(request.state, "request_id", None)}
        if duplicate:
            response["duplicate"] = True
        return response
    def execute():
        result = _pipeline(container, payload).run(
            input_text=payload.input_text,
            expected_output=payload.expected_output,
            model=payload.model,
            provider=payload.provider,
            threshold=payload.threshold,
            **payload.options,
        )
        report = result.evaluation.report
        return {
            "evaluation_id": result.evaluation.evaluation_id,
            "passed": report.passed,
            "aggregate_score": report.aggregate_score,
            "run_id": result.evaluation.run_id,
            "trace_id": result.evaluation.trace_id,
        }

    try:
        if idempotency_key:
            fingerprint = request.app.state.idempotency.fingerprint(payload.model_dump())
            outcome, job_id = request.app.state.idempotency.reserve(
                idempotency_key,
                fingerprint,
                lambda: request.app.state.jobs.submit(
                    "evaluation", execute,
                    correlation_id=getattr(request.state, "request_id", None),
                    tenant_id=principal.tenant_id if isinstance(principal, Principal) else None,
                ).job_id,
            )
            if outcome == "conflict":
                raise HTTPException(status_code=409, detail="Idempotency-Key was used with a different request.")
            job = request.app.state.jobs.get(job_id)
            if outcome == "duplicate":
                return {"job_id": job.job_id, "job_type": job.job_type, "status": job.status,
                        "request_id": getattr(request.state, "request_id", None), "duplicate": True}
        else:
            job = request.app.state.jobs.submit(
                "evaluation", execute,
                correlation_id=getattr(request.state, "request_id", None),
                tenant_id=principal.tenant_id if isinstance(principal, Principal) else None,
            )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {
        "job_id": job.job_id,
        "job_type": job.job_type,
        "status": job.status,
        "request_id": getattr(request.state, "request_id", None),
    }
