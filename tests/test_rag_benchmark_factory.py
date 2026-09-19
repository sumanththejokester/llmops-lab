from unittest.mock import Mock

import pytest

from app.rag_benchmark.factory import (
    RAGBenchmarkEvaluationFactory,
)
from app.rag_benchmark.models import (
    RAGBenchmarkModel,
)
from app.rag_benchmark.pipeline import (
    RAGBenchmarkPipeline,
)
from app.rag_evaluation.unified_runner import (
    RAGUnifiedEvaluationRunner,
)


def create_pipeline():
    return RAGBenchmarkPipeline(
        retrieval_pipeline=Mock(),
        context_builder=Mock(),
        citation_builder=Mock(),
        prompt_builder=Mock(),
        generation_service=Mock(),
        generation_evaluator=Mock(),
        gateway=Mock(),
    )


def create_factory():
    return RAGBenchmarkEvaluationFactory(
        pipeline=create_pipeline(),
    )


def test_factory_requires_pipeline():
    with pytest.raises(TypeError):
        RAGBenchmarkEvaluationFactory(
            pipeline=None,
        )


def test_factory_creates_runner():
    factory = create_factory()

    model = RAGBenchmarkModel(
        provider="ollama",
        model="qwen3:4b",
    )

    runner = factory.create(model)

    assert isinstance(
        runner,
        RAGUnifiedEvaluationRunner,
    )


def test_factory_rejects_invalid_model():
    factory = create_factory()

    with pytest.raises(TypeError):
        factory.create("qwen3:4b")


def test_factory_uses_shared_pipeline():
    pipeline = create_pipeline()

    factory = RAGBenchmarkEvaluationFactory(
        pipeline=pipeline,
    )

    runner = factory.create(
        RAGBenchmarkModel(
            provider="ollama",
            model="qwen3:4b",
        )
    )

    assert (
        runner._retrieval_pipeline
        is pipeline.retrieval_pipeline
    )

    assert (
        runner._context_builder
        is pipeline.context_builder
    )

    assert (
        runner._citation_builder
        is pipeline.citation_builder
    )

    assert (
        runner._prompt_builder
        is pipeline.prompt_builder
    )

    assert (
        runner._generation_service
        is pipeline.generation_service
    )

    assert (
        runner._generation_evaluator
        is pipeline.generation_evaluator
    )