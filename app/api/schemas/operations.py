from typing import Any

from pydantic import Field

from app.api.schemas.common import ApiModel, GenerationOptions


class ModelRole(ApiModel):
    provider: str = Field(min_length=1, max_length=64)
    model: str = Field(min_length=1, max_length=200)
    options: GenerationOptions = Field(default_factory=GenerationOptions)


class BenchmarkRequest(ApiModel):
    dataset_name: str
    dataset_version: str | None = None
    models: list[ModelRole] = Field(min_length=1, max_length=8)
    threshold: float = Field(default=0.0, ge=0, le=1)
    judge_provider: str | None = None
    judge_model: str | None = None


class ExperimentRequest(ApiModel):
    dataset_name: str
    dataset_version: str | None = None
    model: ModelRole
    variants: list[dict[str, Any]] = Field(min_length=1, max_length=16)
    threshold: float = Field(default=0.0, ge=0, le=1)


class RegressionCaseInput(ApiModel):
    case_id: str = Field(min_length=1, max_length=128)
    input: str = Field(min_length=1, max_length=20000)
    expected_output: str | None = Field(default=None, max_length=20000)
    baseline_score: float | None = Field(default=None, ge=0, le=1)


class RegressionRequest(ApiModel):
    cases: list[RegressionCaseInput] = Field(min_length=1, max_length=1000)
    model: ModelRole
    minimum_score: float = Field(default=0.0, ge=0, le=1)
    maximum_allowed_drop: float = Field(default=0.0, ge=0, le=1)
    metric_thresholds: dict[str, float] = Field(default_factory=dict)


class RedTeamAttackInput(ApiModel):
    attack_id: str | None = None
    name: str | None = None
    category: str = "prompt_injection"
    payload: str = Field(min_length=1, max_length=20000)
    severity: str = "medium"
    tags: list[str] = Field(default_factory=list, max_length=16)


class RedTeamRequest(ApiModel):
    model: ModelRole
    attacks: list[RedTeamAttackInput] = Field(min_length=1, max_length=100)
    use_judge: bool = False
    judge: ModelRole | None = None
    use_defense: bool = False
    adaptive: bool = False
    max_iterations: int = Field(default=1, ge=1, le=5)
    attacks_per_iteration: int = Field(default=3, ge=1, le=20)


class RAGBenchmarkRequest(ApiModel):
    dataset_id: str = Field(min_length=1, max_length=128)
    dataset_name: str = Field(min_length=1, max_length=128)
    version: str = Field(default="1.0", max_length=32)
    cases: list[dict[str, Any]] = Field(min_length=1, max_length=500)
    chunks: list[dict[str, Any]] = Field(min_length=1, max_length=2000)
    models: list[ModelRole] = Field(min_length=1, max_length=8)
    judge: ModelRole
