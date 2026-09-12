from app.evaluation.base import Evaluator
from app.evaluation.result import MetricResult
from app.evaluation.embedding import EmbeddingProvider
from app.evaluation.similarity import cosine_similarity


class EmbeddingSimilarityEvaluator(Evaluator):

    def __init__(
        self,
        embedding_provider: EmbeddingProvider,
    ):
        self.embedding_provider = embedding_provider

    @property
    def name(self) -> str:
        return "embedding_similarity"

    def evaluate(
        self,
        input_text: str,
        output: str,
        expected_output: str | None = None,
    ) -> MetricResult:

        if expected_output is None:
            raise ValueError(
                "expected_output is required for embedding similarity"
            )

        embeddings = self.embedding_provider.embed(
            [
                output,
                expected_output,
            ]
        )

        score = cosine_similarity(
            embeddings[0],
            embeddings[1],
        )

        return MetricResult(
            name=self.name,
            score=score,
            metadata={
                "embedding_model": getattr(
                    self.embedding_provider,
                    "model_name",
                    None,
                ),
            },
        )