from app.evaluation.sentence_transformer import (
    SentenceTransformerProvider,
)


def test_sentence_transformer_embedding():
    provider = SentenceTransformerProvider()

    embeddings = provider.embed(
        [
            "The capital of France is Paris.",
            "Paris is the capital of France.",
        ]
    )

    assert len(embeddings) == 2

    assert len(embeddings[0]) > 0
    assert len(embeddings[1]) > 0

    assert len(embeddings[0]) == len(embeddings[1])