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
                    "think": config.think,
                },
                "prompt_characters": prompt.total_characters,
                "operational_metrics": {
                    "latency_ms": result.latency_ms,
                    "prompt_tokens": result.prompt_tokens,
                    "completion_tokens": result.completion_tokens,
                    "tokens_per_second": result.tokens_per_second,
                    "total_tokens": (
                        result.prompt_tokens + result.completion_tokens
                        if result.prompt_tokens is not None
                        and result.completion_tokens is not None
                        else None
                    ),
                },
            },
        )

    def stream(self, prompt: PromptResult, config: RAGGenerationConfig | None = None):
        """Yield native gateway events for a prepared RAG prompt."""
        if not isinstance(prompt, PromptResult):
            raise TypeError("prompt must be a PromptResult.")
        config = config or RAGGenerationConfig()
        yield from self._gateway.stream(
            prompt.full_prompt,
            provider=config.provider,
            model=config.model,
            temperature=config.temperature,
            num_predict=config.max_tokens,
            think=config.think,
        )
