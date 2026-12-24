from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import Field

from app.api.dependencies import ApplicationContainer, get_container
from app.api.schemas.common import ApiModel, ExecutionMetadata, GenerationOptions
from dataclasses import asdict
from app.evaluation.agent_evaluator import AgentEvaluator
from app.evaluation.agent_trajectory import AgentTrajectory
from app.evaluation.expected_trajectory import ExpectedTrajectory, ExpectedToolCall

router = APIRouter(prefix="/api/v1/agents", tags=["agents"])


class AgentRunRequest(ApiModel):
    task: str = Field(min_length=1, max_length=20000)
    model: str | None = None
    provider: str | None = None
    options: GenerationOptions = Field(default_factory=GenerationOptions)
    allowed_tools: list[str] | None = None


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

    result = container.agent_runtime.run(
        payload.task,
        model=payload.model,
        provider=payload.provider,
        **payload.options.model_dump(exclude_none=True),
    )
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


@router.get("/runs/{run_id}")
def get_agent_run(run_id: str, request: Request):
    result = request.app.state.agent_runs.get(run_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Agent run not found.")
    return {
        "run_id": result.run_id,
        "trace_id": result.trace_id,
        "success": result.success,
        "output": result.output,
        "error": result.error,
        "model": result.model,
        "provider": result.provider,
        "steps": [asdict(step) for step in result.steps],
        "metadata": result.metadata,
    }


@router.get("/runs/{run_id}/trajectory")
def get_agent_trajectory(run_id: str, request: Request):
    result = request.app.state.agent_runs.get(run_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Agent run not found.")
    trajectory = AgentTrajectory.from_agent_result(result)
    return {
        "run_id": run_id, "trace_id": result.trace_id, "input_text": trajectory.input_text,
        "final_output": trajectory.final_output, "success": trajectory.success,
        "step_count": trajectory.step_count, "tool_call_count": trajectory.tool_call_count,
        "tool_failure_count": trajectory.tool_failure_count,
        "steps": [asdict(step) for step in trajectory.steps], "error": trajectory.error,
    }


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
