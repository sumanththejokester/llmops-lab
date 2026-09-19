import pytest

from app.rag.generation.models import (
    RAGGenerationConfig,
    RAGGenerationResult,
)
from app.rag.generation.service import RAGGenerationService
from app.rag.prompting.models import PromptResult


class FakeGenerationResult:
    def __init__(
        self,
        text: str,
        latency_ms: float = 1250.0,
        prompt_tokens: int = 100,
        completion_tokens: int = 25,
        tokens_per_second: float = 20.0,
    ) -> None:
        self.text = text
        self.latency_ms = latency_ms
        self.prompt_tokens = prompt_tokens
        self.completion_tokens = completion_tokens
        self.tokens_per_second = tokens_per_second


class FakeGateway:
    def __init__(self) -> None:
        self.calls = []

    def generate(self, prompt, **kwargs):
        self.calls.append(
            {
                "prompt": prompt,
                "kwargs": kwargs,
            }
        )

        return FakeGenerationResult(
            "Python is a programming language."
        )


def make_prompt() -> PromptResult:
    return PromptResult(
        system_prompt="You are a helpful assistant.",
        user_prompt="QUESTION:\nWhat is Python?",
        full_prompt=(
            "SYSTEM:\nYou are a helpful assistant.\n\n"
            "QUESTION:\nWhat is Python?"
        ),
    )


def test_generation_service_returns_result():
    gateway = FakeGateway()
    service = RAGGenerationService.__new__(RAGGenerationService)
    service._gateway = gateway

    result = service.generate(make_prompt())

    assert isinstance(result, RAGGenerationResult)
    assert result.answer == "Python is a programming language."


def test_generation_service_passes_model_configuration():
    gateway = FakeGateway()
    service = RAGGenerationService.__new__(RAGGenerationService)
    service._gateway = gateway

    config = RAGGenerationConfig(
        provider="ollama",
        model="llama3.2:3b",
        temperature=0.4,
        max_tokens=300,
    )

    service.generate(make_prompt(), config)

    call = gateway.calls[0]

    assert call["kwargs"]["provider"] == "ollama"
    assert call["kwargs"]["model"] == "llama3.2:3b"
    assert call["kwargs"]["temperature"] == 0.4
    assert call["kwargs"]["num_predict"] == 300


def test_generation_service_passes_full_prompt():
    gateway = FakeGateway()
    service = RAGGenerationService.__new__(RAGGenerationService)
    service._gateway = gateway

    prompt = make_prompt()

    service.generate(prompt)

    assert gateway.calls[0]["prompt"] == prompt.full_prompt


def test_generation_service_metadata():
    gateway = FakeGateway()
    service = RAGGenerationService.__new__(RAGGenerationService)
    service._gateway = gateway

    result = service.generate(make_prompt())

    assert result.metadata["prompt_characters"] > 0
    assert result.metadata["generation_config"]["temperature"] == 0.2
    assert result.metadata["generation_config"]["max_tokens"] == 5000


def test_invalid_prompt():
    gateway = FakeGateway()
    service = RAGGenerationService.__new__(RAGGenerationService)
    service._gateway = gateway

    with pytest.raises(TypeError):
        service.generate("invalid")


def test_default_configuration():
    gateway = FakeGateway()
    service = RAGGenerationService.__new__(RAGGenerationService)
    service._gateway = gateway

    result = service.generate(make_prompt())

    assert result.model == "qwen3:4b"
    assert result.provider == "ollama"


def test_custom_configuration():
    gateway = FakeGateway()
    service = RAGGenerationService.__new__(RAGGenerationService)
    service._gateway = gateway

    config = RAGGenerationConfig(
        model="llama3.2:3b",
        temperature=0.7,
        max_tokens=200,
    )

    result = service.generate(make_prompt(), config)

    assert result.model == "llama3.2:3b"
    assert result.provider == "ollama"


def test_generation_answer_is_preserved():
    gateway = FakeGateway()
    service = RAGGenerationService.__new__(RAGGenerationService)
    service._gateway = gateway

    result = service.generate(make_prompt())

    assert result.answer.startswith("Python")


def test_gateway_is_called_once():
    gateway = FakeGateway()
    service = RAGGenerationService.__new__(RAGGenerationService)
    service._gateway = gateway

    service.generate(make_prompt())

    assert len(gateway.calls) == 1
    
def test_generation_service_preserves_operational_metrics():
    gateway = FakeGateway()
    service = RAGGenerationService.__new__(
        RAGGenerationService
    )
    service._gateway = gateway

    result = service.generate(make_prompt())

    metrics = result.metadata[
        "operational_metrics"
    ]

    assert metrics["latency_ms"] == 1250.0
    assert metrics["prompt_tokens"] == 100
    assert metrics["completion_tokens"] == 25
    assert metrics["tokens_per_second"] == 20.0