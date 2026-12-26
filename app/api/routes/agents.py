from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from pydantic import Field

from app.api.dependencies import ApplicationContainer, get_container
from app.api.schemas.common import ApiModel, ExecutionMetadata, GenerationOptions
from dataclasses import asdict
from app.evaluation.agent_evaluator import AgentEvaluator
from app.evaluation.agent_trajectory import AgentTrajectory
from app.evaluation.expected_trajectory import ExpectedTrajectory, ExpectedToolCall
from app.api.durable_jobs import DurableIdempotencyConflict, DurableJobError
from app.security.auth import Principal, current_principal
from app.security.tool_policy import authorize_tool

router = APIRouter(prefix="/api/v1/agents", tags=["agents"])


class AgentRunRequest(ApiModel):
    task: str = Field(min_length=1, max_length=20000)
    model: str | None = None
    provider: str | None = None
    options: GenerationOptions = Field(default_factory=GenerationOptions)
    allowed_tools: list[str] | None = None
    conversation_id: str | None = None


class AgentRunResponse(ApiModel):
    success: bool
    output: str | None
    error: str | None
    execution: ExecutionMetadata
    metadata: dict


@router.get("/tools")
def list_tools(container: ApplicationContainer = Depends(get_container)):
    return {
        "tools": container.agent_runtime.executor.tool_registry.list(),
        "python_enabled": "python"
        in container.agent_runtime.executor.tool_registry.list(),
        "browser_enabled": "browser"
        in container.agent_runtime.executor.tool_registry.list(),
    }


@router.post("/runs", response_model=AgentRunResponse)
def run_agent(
    payload: AgentRunRequest,
    request: Request,
    container: ApplicationContainer = Depends(get_container),
    principal: Principal = Depends(current_principal),
):
    if payload.allowed_tools is not None:
        server_tools = set(
            container.agent_runtime.executor.tool_registry.list()
        )
        if not set(payload.allowed_tools).issubset(server_tools):
            raise HTTPException(
                status_code=403,
                detail="Requested tools are not enabled by server policy.",
            )
        for tool_name in payload.allowed_tools:
            decision = authorize_tool(role=principal.role, tool_name=tool_name, configured=True, explicit_tools=set(payload.allowed_tools))
            if not decision.allowed:
                raise HTTPException(status_code=403, detail=decision.reason)

    result = container.agent_runtime.run(
        payload.task,
        model=payload.model,
        provider=payload.provider,
        conversation_id=payload.conversation_id,
        **payload.options.model_dump(exclude_none=True),
    )
    result.metadata = dict(result.metadata or {})
    result.metadata["tenant_id"] = principal.tenant_id
    response = AgentRunResponse(
        success=result.success,
        output=result.output,
        error=result.error,
        execution=ExecutionMetadata(
            request_id=getattr(request.state, "request_id", None),
            run_id=getattr(result, "run_id", None),
            trace_id=getattr(result, "trace_id", None),
            requested_model=payload.model,
            actual_model=getattr(result, "model", None),
            provider=getattr(result, "provider", None),
            status="success" if result.success else "failed",
        ),
        metadata=result.metadata,
    )
    request.app.state.agent_runs[result.run_id or response.execution.request_id or str(id(result))] = result
    return response


@router.post("/runs/jobs", status_code=202)
def submit_agent_job(
    payload: AgentRunRequest,
    request: Request,
    container: ApplicationContainer = Depends(get_container),
    principal: Principal = Depends(current_principal),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
):
    manager = request.app.state.jobs
    if not hasattr(manager, "submit_operation"):
        # Keep local mode behavior explicit: the existing synchronous endpoint
        # remains available, while durable async submission requires PostgreSQL.
        raise HTTPException(status_code=503, detail="Durable agent jobs require LLMOPS_JOB_BACKEND=postgresql.")
    if payload.allowed_tools is not None and not set(payload.allowed_tools).issubset(set(container.agent_runtime.executor.tool_registry.list())):
        raise HTTPException(status_code=403, detail="Requested tools are not enabled by server policy.")
    for tool_name in payload.allowed_tools or []:
        decision = authorize_tool(role=principal.role, tool_name=tool_name, configured=True, explicit_tools=set(payload.allowed_tools or []))
        if not decision.allowed:
            raise HTTPException(status_code=403, detail=decision.reason)
    try:
        job, duplicate = manager.submit_operation(
            "agent", payload.model_dump(), correlation_id=getattr(request.state, "request_id", None),
            idempotency_key=idempotency_key, scope="agent",
        )
    except DurableIdempotencyConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except DurableJobError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    response = {"job_id": job.job_id, "job_type": job.job_type, "status": job.status, "request_id": getattr(request.state, "request_id", None)}
    if duplicate:
        response["duplicate"] = True
    return response


@router.get("/runs/{run_id}")
def get_agent_run(run_id: str, request: Request, principal: Principal = Depends(current_principal)):
    result = request.app.state.agent_runs.get(run_id)
    if result is None:
        database = getattr(getattr(request.app.state, "container", None), "database", None)
        if database is not None:
            from app.persistence.execution_repositories import SqlAgentTrajectoryRepository
            result = SqlAgentTrajectoryRepository(database).get(run_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Agent run not found.")
    if principal.auth_type != "development" and (getattr(result, "metadata", None) or result.get("metadata", {}) if isinstance(result, dict) else {}).get("tenant_id") != principal.tenant_id:
        raise HTTPException(status_code=404, detail="Agent run not found.")
    if isinstance(result, dict):
        return result
    return {
        "run_id": result.run_id, "trace_id": result.trace_id,
        "success": result.success, "output": result.output,
        "error": result.error, "model": result.model, "provider": result.provider,
        "steps": [asdict(step) for step in result.steps], "metadata": result.metadata,
    }


@router.get("/runs/{run_id}/trajectory")
def get_agent_trajectory(run_id: str, request: Request, principal: Principal = Depends(current_principal)):
    result = request.app.state.agent_runs.get(run_id)
    if result is None:
        database = getattr(getattr(request.app.state, "container", None), "database", None)
        if database is not None:
            from app.persistence.execution_repositories import SqlAgentTrajectoryRepository
            result = SqlAgentTrajectoryRepository(database).get(run_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Agent run not found.")
    if principal.auth_type != "development" and (getattr(result, "metadata", None) or result.get("metadata", {}) if isinstance(result, dict) else {}).get("tenant_id") != principal.tenant_id:
        raise HTTPException(status_code=404, detail="Agent run not found.")
    if isinstance(result, dict):
        return {"run_id": result["run_id"], "trace_id": result.get("trace_id"), "input_text": result.get("input_text"), "final_output": result.get("output"), "success": result.get("success", False), "step_count": len(result.get("steps", [])), "tool_call_count": sum(1 for step in result.get("steps", []) if step.get("tool_name")), "tool_failure_count": sum(1 for step in result.get("steps", []) if step.get("status") == "failed"), "steps": result.get("steps", []), "error": result.get("error")}
    trajectory = AgentTrajectory.from_agent_result(result)
    return {
        "run_id": run_id, "trace_id": result.trace_id, "input_text": trajectory.input_text,
        "final_output": trajectory.final_output, "success": trajectory.success,
        "step_count": trajectory.step_count, "tool_call_count": trajectory.tool_call_count,
        "tool_failure_count": trajectory.tool_failure_count,
        "steps": [asdict(step) for step in trajectory.steps], "error": trajectory.error,
    }


@router.get("/runs")
def list_agent_runs(request: Request, limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0), principal: Principal = Depends(current_principal)):
    database = getattr(getattr(request.app.state, "container", None), "database", None)
    if database is not None:
        from app.persistence.execution_repositories import SqlAgentTrajectoryRepository
        result = SqlAgentTrajectoryRepository(database).list(limit=limit, offset=offset)
        if principal.auth_type != "development":
            result["items"] = [item for item in result["items"] if (item.get("metadata") or {}).get("tenant_id") == principal.tenant_id]
            result["total"] = len(result["items"])
        return result
    all_items = list(request.app.state.agent_runs.values())
    if principal.auth_type != "development":
        all_items = [item for item in all_items if (item.metadata or {}).get("tenant_id") == principal.tenant_id]
    items = all_items[offset:offset + limit]
    return {"items": [{"run_id": item.run_id, "trace_id": item.trace_id, "success": item.success, "output": item.output, "error": item.error} for item in items], "total": len(all_items), "limit": limit, "offset": offset}


class AgentEvaluationRequest(ApiModel):
    expected_output: str | None = None
    expected_tools: list[str] = Field(default_factory=list)
    max_steps: int | None = Field(default=None, ge=1, le=100)


@router.post("/runs/{run_id}/evaluate")
def evaluate_agent_run(run_id: str, payload: AgentEvaluationRequest, request: Request):
    result = request.app.state.agent_runs.get(run_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Agent run not found.")
    trajectory = AgentTrajectory.from_agent_result(result)
    expected = ExpectedTrajectory(
        expected_output=payload.expected_output,
        expected_tools=[ExpectedToolCall(tool_name=name) for name in payload.expected_tools],
        max_steps=payload.max_steps,
    )
    evaluation = AgentEvaluator().evaluate(trajectory, expected)
    return asdict(evaluation)
