from unittest.mock import Mock

from app.rag.context.models import ContextItem, ContextResult
from app.rag_evaluation.models import (
    RAGEvaluationCase,
    RAGEvaluationDataset,
)
from app.rag.models import DocumentChunk
from app.rag.reranking.models import (
    RerankedChunk,
    RerankingResult,
)
from app.rag_evaluation.generation_models import (
    RAGGenerationEvaluationResult,
    RAGGenerationMetricResult,
)
from app.rag_evaluation.retrieval_metrics import (
    RetrievalMetricResult,
)
from app.rag_evaluation.unified_models import (
    RAGUnifiedEvaluationResult,
)
from app.rag_evaluation.unified_runner import (
    RAGUnifiedEvaluationRunner,
)


def make_case() -> RAGEvaluationCase:
    return RAGEvaluationCase(
        case_id="case-1",
        question="What is RAG?",
        expected_answer="RAG retrieves relevant context.",
        relevant_chunks=["chunk-1"],
    )


def make_dataset() -> RAGEvaluationDataset:
    return RAGEvaluationDataset(
        dataset_id="dataset-1",
        name="RAG Test Dataset",
        cases=[make_case()],
    )


def make_reranking_result() -> RerankingResult:
    chunk = DocumentChunk(
        chunk_id="chunk-1",
        document_id="doc-1",
        content="RAG retrieves relevant context.",
        chunk_index=0,
    )

    reranked_chunk = RerankedChunk(
        chunk=chunk,
        score=0.95,
        rank=1,
    )

    return RerankingResult(
        query="What is RAG?",
        chunks=[reranked_chunk],
    )


def make_context_result() -> ContextResult:
    item = ContextItem(
        context_id="context-1",
        chunk_id="chunk-1",
        content="RAG retrieves relevant context.",
        score=0.95,
        rank=1,
    )

    return ContextResult(
        items=[item],
        text="RAG retrieves relevant context.",
        total_characters=len(
            "RAG retrieves relevant context."
        ),
    )


def make_generation_evaluation() -> (
    RAGGenerationEvaluationResult
):
    return RAGGenerationEvaluationResult(
        case_id="case-1",
        question="What is RAG?",
        expected_answer="RAG retrieves relevant context.",
        generated_answer="RAG retrieves relevant context.",
        context=["RAG retrieves relevant context."],
        metrics=RAGGenerationMetricResult(
            answer_relevance=1.0,
            faithfulness=1.0,
            correctness=1.0,
        ),
    )


def make_runner():
    retrieval_pipeline = Mock()

    retrieval_pipeline.run.return_value = (
        make_reranking_result()
    )

    context_builder = Mock()

    context_builder.build.return_value = (
        make_context_result()
    )

    citation_builder = Mock()

    citation_builder.build.return_value = Mock(
        citations=[]
    )

    prompt_builder = Mock()

    prompt_builder.build.return_value = Mock(
        full_prompt="Answer the question using the context."
    )

    generation_service = Mock()

    generation_service.generate.return_value = Mock(
        answer="RAG retrieves relevant context.",
        provider="ollama",
        model="qwen3:4b",
    )

    generation_evaluator = Mock()

    generation_evaluator.judge = Mock(
        provider="ollama",
        model="qwen3:4b",
    )

    generation_evaluator.evaluate.return_value = (
        make_generation_evaluation()
    )

    runner = RAGUnifiedEvaluationRunner(
        retrieval_pipeline=retrieval_pipeline,
        context_builder=context_builder,
        citation_builder=citation_builder,
        prompt_builder=prompt_builder,
        generation_service=generation_service,
        generation_evaluator=generation_evaluator,
    )

    return (
        runner,
        retrieval_pipeline,
        context_builder,
        citation_builder,
        prompt_builder,
        generation_service,
        generation_evaluator,
    )


def test_runner_evaluates_one_case():
    (
        runner,
        retrieval_pipeline,
        context_builder,
        citation_builder,
        prompt_builder,
        generation_service,
        generation_evaluator,
    ) = make_runner()

    run = runner.run(
        dataset=make_dataset()
    )

    assert run.total_cases == 1
    assert run.evaluated_cases == 1
    assert run.failed_cases == 0

    result = run.results[0]

    assert isinstance(
        result,
        RAGUnifiedEvaluationResult,
    )

    assert result.case_id == "case-1"
    assert result.retrieved_chunks == ["chunk-1"]
    assert result.relevant_chunks == ["chunk-1"]

    assert result.generated_answer == (
        "RAG retrieves relevant context."
    )

    assert (
        result.retrieval_metrics.recall_at_k
        == 1.0
    )

    assert (
        result.retrieval_metrics.precision_at_k
        == 1.0
    )

    assert (
        result.retrieval_metrics.reciprocal_rank
        == 1.0
    )

    assert (
        result.generation_metrics.answer_relevance
        == 1.0
    )

    assert (
        result.generation_metrics.faithfulness
        == 1.0
    )

    assert (
        result.generation_metrics.correctness
        == 1.0
    )


def test_runner_executes_retrieval_once():
    (
        runner,
        retrieval_pipeline,
        *_,
    ) = make_runner()

    runner.run(
        dataset=make_dataset()
    )

    retrieval_pipeline.run.assert_called_once()


def test_runner_passes_context_to_generation_judge():
    (
        runner,
        _retrieval_pipeline,
        _context_builder,
        _citation_builder,
        _prompt_builder,
        _generation_service,
        generation_evaluator,
    ) = make_runner()

    runner.run(
        dataset=make_dataset()
    )

    generation_evaluator.evaluate.assert_called_once()

    kwargs = (
        generation_evaluator
        .evaluate.call_args.kwargs
    )

    assert kwargs["case_id"] == "case-1"

    assert kwargs["question"] == (
        "What is RAG?"
    )

    assert kwargs["generated_answer"] == (
        "RAG retrieves relevant context."
    )

    assert kwargs["expected_answer"] == (
        "RAG retrieves relevant context."
    )

    assert kwargs["context"] == [
        "RAG retrieves relevant context."
    ]


def test_runner_uses_actual_retrieved_chunks():
    (
        runner,
        retrieval_pipeline,
        *_,
    ) = make_runner()

    result = runner.run(
        dataset=make_dataset()
    ).results[0]

    retrieved_result = (
        retrieval_pipeline.run.return_value
    )

    expected_ids = [
        item.chunk.chunk_id
        for item in retrieved_result.chunks
    ]

    assert result.retrieved_chunks == expected_ids


def test_runner_preserves_reranked_context():
    (
        runner,
        _retrieval_pipeline,
        context_builder,
        *_,
    ) = make_runner()

    result = runner.run(
        dataset=make_dataset()
    ).results[0]

    context_result = (
        context_builder.build.return_value
    )

    expected_context = [
        item.content
        for item in context_result.items
    ]

    assert result.context == expected_context


def test_runner_records_case_failure():
    (
        runner,
        retrieval_pipeline,
        *_,
    ) = make_runner()

    retrieval_pipeline.run.side_effect = (
        RuntimeError("Retrieval failed.")
    )

    run = runner.run(
        dataset=make_dataset()
    )

    assert run.total_cases == 1
    assert run.evaluated_cases == 0
    assert run.failed_cases == 1

    assert run.failures[0]["case_id"] == (
        "case-1"
    )

    assert "Retrieval failed." in (
        run.failures[0]["error"]
    )


def test_runner_handles_multiple_cases():
    (
        runner,
        retrieval_pipeline,
        *_,
    ) = make_runner()

    dataset = RAGEvaluationDataset(
        dataset_id="dataset-1",
        name="Multi Case Dataset",
        cases=[
            make_case(),
            RAGEvaluationCase(
                case_id="case-2",
                question="What does RAG use?",
                expected_answer="Retrieved context.",
                relevant_chunks=["chunk-1"],
            ),
        ],
    )

    run = runner.run(
        dataset=dataset
    )

    assert run.total_cases == 2
    assert run.evaluated_cases == 2
    assert run.failed_cases == 0

    assert retrieval_pipeline.run.call_count == 2

def test_runner_passes_generation_config_to_generation_service():
    from app.rag.generation.models import (
        RAGGenerationConfig,
    )

    (
        runner,
        _retrieval_pipeline,
        _context_builder,
        _citation_builder,
        _prompt_builder,
        generation_service,
        _generation_evaluator,
    ) = make_runner()

    generation_config = RAGGenerationConfig(
        provider="ollama",
        model="llama3.2:3b",
        temperature=0.3,
        max_tokens=250,
        think=False,
    )

    runner.run(
        dataset=make_dataset(),
        generation_config=generation_config,
    )

    generation_service.generate.assert_called_once()

    kwargs = (
        generation_service
        .generate.call_args.kwargs
    )

    assert kwargs["config"] is generation_config
    assert kwargs["config"].provider == "ollama"
    assert kwargs["config"].model == "llama3.2:3b"
    assert kwargs["config"].temperature == 0.3
    assert kwargs["config"].max_tokens == 250
    assert kwargs["config"].think is False