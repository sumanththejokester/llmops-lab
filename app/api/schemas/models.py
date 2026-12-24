from typing import Any

from app.api.schemas.common import ApiModel


class ModelResponse(ApiModel):
    provider: str
    model: str
    display_name: str
    enabled: bool
    execution: str
    credential_required: bool
    free_eligibility: str
    eligibility_verified: bool
    capabilities: list[str]
    metadata: dict[str, Any]


class ModelListResponse(ApiModel):
    items: list[ModelResponse]
    total: int
