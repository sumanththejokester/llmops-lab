from app.rag.chunking.models import ChunkingConfig
from app.rag.chunking.semantic import SemanticChunkingStrategy
from app.rag.embeddings.sentence_transformer import SentenceTransformerProvider
from app.rag.models import Document


def test_semantic_chunking_with_real_embedding_model() -> None:
    document = Document(
        document_id="integration-doc-1",
        filename="topics.txt",
        content=(
            "Python is a programming language used to build software applications. "
            "Developers use Python for automation, web applications, and data processing. "
            "Python has a large ecosystem of libraries and frameworks. "
            "The Pacific Ocean is the largest ocean on Earth. "
            "It covers more area than any other ocean and contains thousands of islands. "
            "Marine ecosystems in the Pacific support a wide variety of species."
        ),
        content_type="text/plain",
    )

    embedding_provider = SentenceTransformerProvider(
        model_name="BAAI/bge-small-en-v1.5"
    )

    strategy = SemanticChunkingStrategy(embedding_provider)

    config = ChunkingConfig(
        strategy="semantic",
        chunk_size=500,
        chunk_overlap=0,
        similarity_threshold=0.70,
        min_chunk_size=50,
    )

    result = strategy.chunk(document, config)

    assert result.count >= 2
    assert result.strategy == "semantic"

    assert result.metadata["embedding_model"] == "BAAI/bge-small-en-v1.5"
    assert result.metadata["unit_count"] == 6
    assert len(result.metadata["similarity_scores"]) == 5

    assert all(
        isinstance(score, float)
        for score in result.metadata["similarity_scores"]
    )

    assert all(
        chunk.document_id == document.document_id
        for chunk in result.chunks
    )