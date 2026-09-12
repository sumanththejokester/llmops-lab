from app.evaluation.semantic import (
    EmbeddingSimilarityEvaluator,
)
from app.evaluation.sentence_transformer import (
    SentenceTransformerProvider,
)


def main():

    provider = SentenceTransformerProvider()

    evaluator = EmbeddingSimilarityEvaluator(
        embedding_provider=provider
    )

    examples = [
        (
            "Paris is the capital of France.",
            "The capital city of France is Paris.",
        ),
        (
            "Paris is the capital of France.",
            "The capital of France is Berlin.",
        ),
        (
            "A dog is an animal.",
            "Dogs are animals.",
        ),
    ]

    for output, expected in examples:

        result = evaluator.evaluate(
            input_text="",
            output=output,
            expected_output=expected,
        )

        print()
        print("Output:   ", output)
        print("Expected: ", expected)
        print("Score:    ", result.score)


if __name__ == "__main__":
    main()