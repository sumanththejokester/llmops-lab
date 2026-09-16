from sentence_transformers import SentenceTransformer

from app.rag.embeddings.provider import EmbeddingProvider


class SentenceTransformerProvider(EmbeddingProvider):
    """Local embedding provider using Sentence Transformers."""

    def __init__(
        self,
        model_name: str = "BAAI/bge-small-en-v1.5",
    ) -> None:
        self._model_name = model_name
        self._model = SentenceTransformer(
            model_name,
            device="cpu",
        )

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def dimensions(self) -> int:
        return self._model.get_embedding_dimension()

    def embed(self, text: str) -> list[float]:
        if not isinstance(text, str):
            raise TypeError("text must be a string.")

        if not text.strip():
            raise ValueError("text cannot be empty.")

        embedding = self._model.encode(
            text,
            normalize_embeddings=True,
        )

        return embedding.tolist()

    def embed_batch(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        if not texts:
            raise ValueError(
                "texts cannot be empty."
            )

        if any(
            not isinstance(text, str)
            for text in texts
        ):
            raise TypeError(
                "texts must contain only strings."
            )

        if any(
            not text.strip()
            for text in texts
        ):
            raise ValueError(
                "texts cannot contain empty strings."
            )

        embeddings = self._model.encode(
            texts,
            normalize_embeddings=True,
        )

        return embeddings.tolist()