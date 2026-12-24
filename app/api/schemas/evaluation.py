from pydantic import Field

from app.api.schemas.common import ApiModel, ExecutionMetadata


class EvaluationRequest(ApiModel):
    input_text: str = Field(min_length=1, max_length=20000)
    expected_output: str | None = Field(default=None, max_length=20000)
    model: str | None = None
    provider: str | None = None
    threshold: float = Field(default=0.0, ge=0, le=1)
    options: dict = Field(default_factory=dict)
    evaluation_type: str = Field(default="deterministic", pattern="^(deterministic|semantic|judge)$")
    judge_model: str | None = None
    judge_provider: str | None = None


class EvaluationResponse(ApiModel):
    evaluation_id: str
    passed: bool
    aggregate_score: float
    metrics: list[dict]
    execution: ExecutionMetadata
