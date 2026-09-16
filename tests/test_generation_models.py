import pytest

from app.rag.generation.models import (
    RAGGenerationConfig,
    RAGGenerationResult,
)
from app.rag.citations.models import Citation


def test_default_generation_config():
    config = RAGGenerationConfig()

    assert config.provider == "ollama"
    assert config.model == "qwen3:4b"
    assert config.temperature == 0.2
    assert config.max_tokens == 5000


def test_custom_generation_config():
    config = RAGGenerationConfig(
        provider="ollama",
        model="llama3.2:3b",
        temperature=0.5,
        max_tokens=5000,
    )

    assert config.model == "llama3.2:3b"
    assert config.temperature == 0.5
    assert config.max_tokens == 5000


def test_empty_provider():
    with pytest.raises(ValueError):
        RAGGenerationConfig(provider="   ")


def test_empty_model():
    with pytest.raises(ValueError):
        RAGGenerationConfig(model="   ")


def test_negative_temperature():
    with pytest.raises(ValueError):
        RAGGenerationConfig(temperature=-0.1)


def test_invalid_max_tokens():
    with pytest.raises(ValueError):
        RAGGenerationConfig(max_tokens=0)


def test_generation_result():
    result = RAGGenerationResult(
        answer="Python is a programming language.",
        model="qwen3:4b",
        provider="ollama",
    )

    assert result.answer == "Python is a programming language."
    assert result.model == "qwen3:4b"
    assert result.provider == "ollama"


def test_empty_model_in_result():
    with pytest.raises(ValueError):
        RAGGenerationResult(
            answer="Answer",
            model="",
            provider="ollama",
        )


def test_empty_provider_in_result():
    with pytest.raises(ValueError):
        RAGGenerationResult(
            answer="Answer",
            model="qwen3:4b",
            provider="",
        )


def test_non_string_answer():
    with pytest.raises(TypeError):
        RAGGenerationResult(
            answer=123,
            model="qwen3:4b",
            provider="ollama",
        )
        
def test_generation_result_with_citations():
    citation = Citation(
        citation_id="citation-1",
        chunk_id="chunk-1",
        rank=1,
        score=0.95,
        source="company_policy.pdf",
        page=3,
    )

    result = RAGGenerationResult(
        answer="The budget is 50,000 rupees.",
        model="qwen3:4b",
        provider="ollama",
        citations=[citation],
    )

    assert result.citations == [citation]
    assert result.citations[0].source == "company_policy.pdf"


def test_generation_result_defaults_to_empty_citations():
    result = RAGGenerationResult(
        answer="Answer",
        model="qwen3:4b",
        provider="ollama",
    )

    assert result.citations == []


def test_invalid_citations_type():
    with pytest.raises(TypeError):
        RAGGenerationResult(
            answer="Answer",
            model="qwen3:4b",
            provider="ollama",
            citations="invalid",
        )