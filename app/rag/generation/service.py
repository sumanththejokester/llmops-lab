from __future__ import annotations

from app.models.gateway import ModelGateway
from app.rag.generation.models import (
    RAGGenerationConfig,
    RAGGenerationResult,
)
from app.rag.prompting.models import PromptResult
from app.rag.citations.builder import CitationBuilder
from app.rag.context.models import ContextResult


class RAGGenerationService:
    def __init__(self, gateway: ModelGateway) -> None:
        if not isinstance(gateway, ModelGateway):
            raise TypeError("gateway must be a ModelGateway.")

        self._gateway = gateway

    def generate(
        self,
        prompt: PromptResult,
        config: RAGGenerationConfig | None = None,
    ) -> RAGGenerationResult:
        if not isinstance(prompt, PromptResult):
            raise TypeError("prompt must be a PromptResult.")

        config = config or RAGGenerationConfig()

        result = self._gateway.generate(
            prompt.full_prompt,
            provider=config.provider,
            model=config.model,
            temperature=config.temperature,
            num_predict=config.max_tokens,
            think=config.think,
        )

        return RAGGenerationResult(
            answer=result.text,
            model=config.model,
            provider=config.provider,
            metadata={
                "generation_config": {
                    "temperature": config.temperature,
                    "max_tokens": config.max_tokens,
                },
                "prompt_characters": prompt.total_characters,
                "generation_config": {
                    "temperature": config.temperature,
                    "max_tokens": config.max_tokens,
                    "think": config.think,
                },
            },
        )