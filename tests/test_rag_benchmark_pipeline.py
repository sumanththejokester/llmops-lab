from unittest.mock import Mock

from app.rag_benchmark.pipeline import (
    RAGBenchmarkPipeline,
)


def test_pipeline_stores_shared_dependencies():
    retrieval_pipeline = Mock()
    context_builder = Mock()
    citation_builder = Mock()
    prompt_builder = Mock()
    generation_service = Mock()
    generation_evaluator = Mock()
    gateway = Mock()

    pipeline = RAGBenchmarkPipeline(
        retrieval_pipeline=retrieval_pipeline,
        context_builder=context_builder,
        citation_builder=citation_builder,
        prompt_builder=prompt_builder,
        generation_service=generation_service,
        generation_evaluator=generation_evaluator,
        gateway=gateway,
    )

    assert pipeline.retrieval_pipeline is retrieval_pipeline
    assert pipeline.context_builder is context_builder
    assert pipeline.citation_builder is citation_builder
    assert pipeline.prompt_builder is prompt_builder
    assert pipeline.generation_service is generation_service
    assert pipeline.generation_evaluator is generation_evaluator
    assert pipeline.gateway is gateway