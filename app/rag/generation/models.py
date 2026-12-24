from dataclasses import dataclass, field
from typing import Any

from app.core.config import settings
from app.rag.citations.models import Citation

@dataclass
class RAGGenerationConfig:
    provider: str = settings.default_provider
    model: str = settings.default_model
    temperature: float = 0.2
    max_tokens: int = 5000
    think: bool = False

    def __post_init__(self) -> None:
        if not self.provider.strip():
            raise ValueError("provider cannot be empty.")

        if not self.model.strip():
            raise ValueError("model cannot be empty.")

        if self.temperature < 0:
            raise ValueError("temperature must be >= 0.")

        if self.max_tokens <= 0:
            raise ValueError("max_tokens must be > 0.")


@dataclass
class RAGGenerationResult:
    answer: str
    model: str
    provider: str
    citations: list[Citation] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.answer, str):
            raise TypeError("answer must be a string.")

        if not self.model.strip():
            raise ValueError("model cannot be empty.")

        if not self.provider.strip():
            raise ValueError("provider cannot be empty.")

        if not isinstance(self.citations, list):
            raise TypeError("citations must be a list.")
