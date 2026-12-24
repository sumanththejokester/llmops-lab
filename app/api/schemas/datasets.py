from typing import Any

from pydantic import Field

from app.api.schemas.common import ApiModel


class DatasetExampleInput(ApiModel):
    input: str = Field(min_length=1, max_length=20000)
    expected_output: str | None = Field(default=None, max_length=20000)
    metadata: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list, max_length=32)


class DatasetCreate(ApiModel):
    name: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
    version: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$")
    description: str | None = Field(default=None, max_length=1000)
    metadata: dict[str, Any] = Field(default_factory=dict)
    examples: list[DatasetExampleInput] = Field(default_factory=list, max_length=10000)


class DatasetResponse(ApiModel):
    name: str
    version: str
    description: str | None
    metadata: dict[str, Any]
    case_count: int
    sha256: str
    examples: list[dict[str, Any]] | None = None


class DatasetListResponse(ApiModel):
    items: list[DatasetResponse]
    total: int
