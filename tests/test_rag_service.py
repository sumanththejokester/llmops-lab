import pytest

from app.rag.service import RAGServiceConfig
from app.rag.chunking.models import ChunkingConfig
from app.rag.context.builder import DefaultContextBuilder
from app.rag.generation.models import RAGGenerationConfig
from app.rag.retrieval.models import RetrievalConfig
from app.rag.reranking.models import RerankingConfig
from unittest.mock import Mock
from app.rag.models import Document

from app.rag.service import RAGService, RAGServiceConfig
from app.rag.vectorstore.models import VectorRecord


def test_default_config():
    config = RAGServiceConfig.default()

    assert isinstance(config.chunking, ChunkingConfig)
    assert isinstance(config.retrieval, RetrievalConfig)
    assert isinstance(config.reranking, RerankingConfig)
    assert isinstance(config.generation, RAGGenerationConfig)
    assert isinstance(config.context_builder, DefaultContextBuilder)


def test_config_accepts_custom_components():
    chunking = ChunkingConfig(
        strategy="fixed",
        chunk_size=300,
    )

    retrieval = RetrievalConfig(
        top_k=10,
    )

    reranking = RerankingConfig(
        top_k=5,
    )

    generation = RAGGenerationConfig(
        model="qwen3:4b",
        max_tokens=300,
    )

    context_builder = DefaultContextBuilder(
        max_characters=4000,
        max_tokens=1000,
    )

    config = RAGServiceConfig(
        chunking=chunking,
        retrieval=retrieval,
        reranking=reranking,
        generation=generation,
        context_builder=context_builder,
    )

    assert config.chunking.chunk_size == 300
    assert config.retrieval.top_k == 10
    assert config.reranking.top_k == 5
    assert config.generation.max_tokens == 300
    assert isinstance(config.context_builder, DefaultContextBuilder)


@pytest.mark.parametrize(
    "field,value",
    [
        ("chunking", "invalid"),
        ("retrieval", "invalid"),
        ("reranking", "invalid"),
        ("generation", "invalid"),
        ("context_builder", "invalid"),
    ],
)
def test_config_rejects_invalid_component(field, value):
    config = {
        "chunking": ChunkingConfig(),
        "retrieval": RetrievalConfig(),
        "reranking": RerankingConfig(),
        "generation": RAGGenerationConfig(),
        "context_builder": DefaultContextBuilder(),
    }

    config[field] = value

    with pytest.raises(TypeError):
        RAGServiceConfig(**config)
        
def test_rag_service_stores_dependencies():
    chunker = Mock()
    embedding_provider = Mock()
    vector_store = Mock()
    retrieval_pipeline = Mock()
    reranker = Mock()
    context_builder = Mock()
    citation_builder = Mock()
    prompt_builder = Mock()
    generation_service = Mock()

    service = RAGService(
        chunker=chunker,
        embedding_provider=embedding_provider,
        vector_store=vector_store,
        retrieval_pipeline=retrieval_pipeline,
        reranker=reranker,
        context_builder=context_builder,
        citation_builder=citation_builder,
        prompt_builder=prompt_builder,
        generation_service=generation_service,
    )

    assert service.chunker is chunker
    assert service.embedding_provider is embedding_provider
    assert service.vector_store is vector_store
    assert service.retrieval_pipeline is retrieval_pipeline
    assert service.reranker is reranker
    assert service.context_builder is context_builder
    assert service.citation_builder is citation_builder
    assert service.prompt_builder is prompt_builder
    assert service.generation_service is generation_service


def test_rag_service_uses_default_config():
    service = RAGService(
        chunker=Mock(),
        embedding_provider=Mock(),
        vector_store=Mock(),
        retrieval_pipeline=Mock(),
        reranker=Mock(),
        context_builder=Mock(),
        citation_builder=Mock(),
        prompt_builder=Mock(),
        generation_service=Mock(),
    )

    assert isinstance(service.config, RAGServiceConfig)


def test_rag_service_accepts_custom_config():
    config = RAGServiceConfig.default()

    service = RAGService(
        chunker=Mock(),
        embedding_provider=Mock(),
        vector_store=Mock(),
        retrieval_pipeline=Mock(),
        reranker=Mock(),
        context_builder=Mock(),
        citation_builder=Mock(),
        prompt_builder=Mock(),
        generation_service=Mock(),
        config=config,
    )

    assert service.config is config
    
def test_prepare_document_chunks_and_indexes():
    document = Document(
        document_id="doc-1",
        filename="test.txt",
        content="This is a test document.",
        content_type="text/plain",
    )

    chunk = Mock()
    chunks = [chunk]

    # Chunker returns a ChunkingResult.
    chunking_result = Mock()
    chunking_result.chunks = chunks

    chunker = Mock()
    chunker.chunk.return_value = chunking_result

    embedding_provider = Mock()
    vector_store = Mock()

    index_result = Mock()

    # Mock VectorIndexer so this test focuses only on RAGService.
    service = RAGService(
        chunker=chunker,
        embedding_provider=embedding_provider,
        vector_store=vector_store,
        retrieval_pipeline=Mock(),
        reranker=Mock(),
        context_builder=Mock(),
        citation_builder=Mock(),
        prompt_builder=Mock(),
        generation_service=Mock(),
    )

    # Replace the imported VectorIndexer at the service module level.
    import app.rag.service as service_module

    original_indexer = service_module.VectorIndexer

    mock_indexer = Mock()
    mock_indexer.return_value.index_chunks.return_value = index_result
    service_module.VectorIndexer = mock_indexer

    try:
        result_chunks, result_index = service._prepare_document(document)

        chunker.chunk.assert_called_once_with(
            document,
            service.config.chunking,
        )

        mock_indexer.assert_called_once_with(
            embedding_provider=embedding_provider,
            vector_store=vector_store,
        )
        
        vector_store.clear.assert_called_once_with()


        mock_indexer.return_value.index_chunks.assert_called_once_with(
            chunks,
        )

        assert result_chunks == chunks
        assert result_index is index_result

    finally:
        service_module.VectorIndexer = original_indexer


def test_prepare_document_rejects_invalid_document():
    service = RAGService(
        chunker=Mock(),
        embedding_provider=Mock(),
        vector_store=Mock(),
        retrieval_pipeline=Mock(),
        reranker=Mock(),
        context_builder=Mock(),
        citation_builder=Mock(),
        prompt_builder=Mock(),
        generation_service=Mock(),
    )

    with pytest.raises(TypeError, match="document must be a Document"):
        service._prepare_document("not a document")
        
def test_retrieve_context_retrieves_and_reranks():
    query = "What is the development budget?"

    reranked_result = Mock()

    retrieval_pipeline = Mock()
    retrieval_pipeline.run.return_value = reranked_result

    service = RAGService(
        chunker=Mock(),
        embedding_provider=Mock(),
        vector_store=Mock(),
        retrieval_pipeline=retrieval_pipeline,
        reranker=Mock(),
        context_builder=Mock(),
        citation_builder=Mock(),
        prompt_builder=Mock(),
        generation_service=Mock(),
    )

    result = service._retrieve_context(query)

    retrieval_pipeline.run.assert_called_once_with(
        query=query,
        retrieval_config=service.config.retrieval,
        reranking_config=service.config.reranking,
    )

    assert result is reranked_result


def test_retrieve_context_rejects_non_string_query():
    service = RAGService(
        chunker=Mock(),
        embedding_provider=Mock(),
        vector_store=Mock(),
        retrieval_pipeline=Mock(),
        reranker=Mock(),
        context_builder=Mock(),
        citation_builder=Mock(),
        prompt_builder=Mock(),
        generation_service=Mock(),
    )

    with pytest.raises(TypeError, match="query must be a string"):
        service._retrieve_context(None)


def test_retrieve_context_rejects_empty_query():
    service = RAGService(
        chunker=Mock(),
        embedding_provider=Mock(),
        vector_store=Mock(),
        retrieval_pipeline=Mock(),
        reranker=Mock(),
        context_builder=Mock(),
        citation_builder=Mock(),
        prompt_builder=Mock(),
        generation_service=Mock(),
    )

    with pytest.raises(ValueError, match="query cannot be empty"):
        service._retrieve_context("   ")
        
def test_build_prompt_builds_context_citations_and_prompt():
    query = "What is the development budget?"

    reranked_result = Mock()
    context_result = Mock()
    citation_result = Mock()
    prompt_result = Mock()

    context_builder = Mock()
    context_builder.build.return_value = context_result

    citation_builder = Mock()
    citation_builder.build.return_value = citation_result

    prompt_builder = Mock()
    prompt_builder.build.return_value = prompt_result

    service = RAGService(
        chunker=Mock(),
        embedding_provider=Mock(),
        vector_store=Mock(),
        retrieval_pipeline=Mock(),
        reranker=Mock(),
        context_builder=context_builder,
        citation_builder=citation_builder,
        prompt_builder=prompt_builder,
        generation_service=Mock(),
    )

    result = service._build_prompt(
        query,
        reranked_result,
    )

    context_builder.build.assert_called_once_with(
        reranked_result,
    )

    citation_builder.build.assert_called_once_with(
        context_result,
    )

    prompt_builder.build.assert_called_once_with(
        query=query,
        context=context_result,
        conversation_history=None,
    )

    assert result == (
        context_result,
        citation_result,
        prompt_result,
    )
    
def test_build_prompt_passes_empty_context_to_prompt_builder():
    query = "What is the answer?"

    reranked_result = Mock()
    context_result = Mock()
    citation_result = Mock()
    prompt_result = Mock()

    context_builder = Mock()
    context_builder.build.return_value = context_result

    citation_builder = Mock()
    citation_builder.build.return_value = citation_result

    prompt_builder = Mock()
    prompt_builder.build.return_value = prompt_result

    service = RAGService(
        chunker=Mock(),
        embedding_provider=Mock(),
        vector_store=Mock(),
        retrieval_pipeline=Mock(),
        reranker=Mock(),
        context_builder=context_builder,
        citation_builder=citation_builder,
        prompt_builder=prompt_builder,
        generation_service=Mock(),
    )

    service._build_prompt(query, reranked_result)

    prompt_builder.build.assert_called_once_with(
        query=query,
        context=context_result,
        conversation_history=None,
    )
    
def test_ask_runs_complete_pipeline():
    document = Document(
        document_id="doc-1",
        filename="policy.txt",
        content="The development budget is 50000 rupees.",
        content_type="text/plain",
    )

    query = "What is the development budget?"

    chunks = [Mock()]
    index_result = Mock()

    reranked_result = Mock()
    reranked_result.chunks = ["chunk-1", "chunk-2"]

    context_result = Mock()
    context_result.count = 2

    citation = Mock()

    citation_result = Mock()
    citation_result.citations = [citation]

    prompt_result = Mock()

    generation_result = Mock()
    generation_result.citations = []
    generation_result.metadata = {}

    chunker = Mock()
    chunker.chunk.return_value = chunks

    retrieval_pipeline = Mock()
    retrieval_pipeline.run.return_value = reranked_result

    context_builder = Mock()
    context_builder.build.return_value = context_result

    citation_builder = Mock()
    citation_builder.build.return_value = citation_result

    prompt_builder = Mock()
    prompt_builder.build.return_value = prompt_result

    generation_service = Mock()
    generation_service.generate.return_value = generation_result

    service = RAGService(
        chunker=chunker,
        embedding_provider=Mock(),
        vector_store=Mock(),
        retrieval_pipeline=retrieval_pipeline,
        reranker=Mock(),
        context_builder=context_builder,
        citation_builder=citation_builder,
        prompt_builder=prompt_builder,
        generation_service=generation_service,
    )

    # Avoid testing VectorIndexer again here.
    service._prepare_document = Mock(
        return_value=(chunks, index_result)
    )

    result = service.ask(
        document=document,
        query=query,
    )

    # ---------------------------------------------------------
    # Preparation
    # ---------------------------------------------------------

    service._prepare_document.assert_not_called()

    # ---------------------------------------------------------
    # Retrieval + reranking
    # ---------------------------------------------------------

    retrieval_pipeline.run.assert_called_once_with(
        query=query,
        retrieval_config=service.config.retrieval,
        reranking_config=service.config.reranking,
    )

    # ---------------------------------------------------------
    # Context
    # ---------------------------------------------------------

    context_builder.build.assert_called_once_with(
        reranked_result,
    )

    # ---------------------------------------------------------
    # Citations
    # ---------------------------------------------------------

    citation_builder.build.assert_called_once_with(
        context_result,
    )

    # ---------------------------------------------------------
    # Prompt
    # ---------------------------------------------------------

    prompt_builder.build.assert_called_once_with(
        query=query,
        context=context_result,
        conversation_history=None,
    )

    # ---------------------------------------------------------
    # Generation
    # ---------------------------------------------------------

    generation_service.generate.assert_called_once_with(
        prompt_result,
        config=service.config.generation,
    )

    # ---------------------------------------------------------
    # Result
    # ---------------------------------------------------------

    assert result is generation_result

    assert result.citations == [citation]

    assert result.metadata["query"] == query
    assert result.metadata["document_id"] == "doc-1"
    assert result.metadata["filename"] == "policy.txt"

    assert result.metadata["retrieved_chunks"] == 2
    assert result.metadata["context_items"] == 2
    
def test_ask_rejects_invalid_document():
    service = RAGService(
        chunker=Mock(),
        embedding_provider=Mock(),
        vector_store=Mock(),
        retrieval_pipeline=Mock(),
        reranker=Mock(),
        context_builder=Mock(),
        citation_builder=Mock(),
        prompt_builder=Mock(),
        generation_service=Mock(),
    )

    with pytest.raises(TypeError, match="document must be a Document"):
        service.ask("invalid", "question")


def test_ask_rejects_invalid_query():
    service = RAGService(
        chunker=Mock(),
        embedding_provider=Mock(),
        vector_store=Mock(),
        retrieval_pipeline=Mock(),
        reranker=Mock(),
        context_builder=Mock(),
        citation_builder=Mock(),
        prompt_builder=Mock(),
        generation_service=Mock(),
    )

    document = Document(
        document_id="doc-1",
        filename="test.txt",
        content="Some content.",
        content_type="text/plain",
    )

    with pytest.raises(TypeError, match="query must be a string"):
        service.ask(document, None)


def test_ask_rejects_empty_query():
    service = RAGService(
        chunker=Mock(),
        embedding_provider=Mock(),
        vector_store=Mock(),
        retrieval_pipeline=Mock(),
        reranker=Mock(),
        context_builder=Mock(),
        citation_builder=Mock(),
        prompt_builder=Mock(),
        generation_service=Mock(),
    )

    document = Document(
        document_id="doc-1",
        filename="test.txt",
        content="Some content.",
        content_type="text/plain",
    )

    with pytest.raises(ValueError, match="query cannot be empty"):
        service.ask(document, "   ")
        

def test_prepare_document_indexes_only_once():
    document = Document(
        document_id="doc-1",
        filename="policy.txt",
        content="The development budget is 50000 rupees.",
        content_type="text/plain",
    )

    chunks = [Mock()]
    index_result = Mock()

    service = RAGService(
        chunker=Mock(),
        embedding_provider=Mock(),
        vector_store=Mock(),
        retrieval_pipeline=Mock(),
        reranker=Mock(),
        context_builder=Mock(),
        citation_builder=Mock(),
        prompt_builder=Mock(),
        generation_service=Mock(),
    )

    service._prepare_document = Mock(
        return_value=(chunks, index_result)
    )

    first_result = service.prepare_document(document)
    second_result = service.prepare_document(document)

    assert first_result == (chunks, index_result)
    assert second_result is None

    service._prepare_document.assert_called_once_with(
        document
    )
    
def test_ask_passes_conversation_history_to_prompt_builder():
    document = Document(
        document_id="doc-1",
        filename="policy.txt",
        content="The development budget is 50000 rupees.",
        content_type="text/plain",
    )

    history = [
        {
            "role": "user",
            "content": "What is the development budget?",
        },
        {
            "role": "assistant",
            "content": "The development budget is 50000 rupees.",
        },
    ]

    reranked_result = Mock()
    reranked_result.chunks = ["chunk-1"]

    context_result = Mock()
    context_result.count = 1

    citation_result = Mock()
    citation_result.citations = []

    prompt_result = Mock()

    generation_result = Mock()
    generation_result.citations = []
    generation_result.metadata = {}

    retrieval_pipeline = Mock()
    retrieval_pipeline.run.return_value = reranked_result

    context_builder = Mock()
    context_builder.build.return_value = context_result

    citation_builder = Mock()
    citation_builder.build.return_value = citation_result

    prompt_builder = Mock()
    prompt_builder.build.return_value = prompt_result

    generation_service = Mock()
    generation_service.generate.return_value = generation_result

    service = RAGService(
        chunker=Mock(),
        embedding_provider=Mock(),
        vector_store=Mock(),
        retrieval_pipeline=retrieval_pipeline,
        reranker=Mock(),
        context_builder=context_builder,
        citation_builder=citation_builder,
        prompt_builder=prompt_builder,
        generation_service=generation_service,
    )

    result = service.ask(
        document=document,
        query="Is that still the budget?",
        conversation_history=history,
    )

    prompt_builder.build.assert_called_once_with(
        query="Is that still the budget?",
        context=context_result,
        conversation_history=history,
    )

    assert result == generation_result