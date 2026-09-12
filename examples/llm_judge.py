from app.evaluation.judge.config import (
    JudgeConfig,
)
from app.evaluation.judge.evaluator import (
    LLMJudgeEvaluator,
)
from app.models.gateway import ModelGateway
from app.evaluation.judge.config import JudgeConfig

def main():

    gateway = ModelGateway()

    evaluator = LLMJudgeEvaluator(
        gateway=gateway,
        model="qwen3:4b",
        provider="ollama",
        config=JudgeConfig(
            temperature=0.0,
            num_predict=512,
            think=False,
        ),
    )

    result = evaluator.evaluate(
        input_text="What is the capital of France?",
        output=(
            "Paris is the capital and largest city "
            "of France."
        ),
        expected_output="Paris",
    )

    print()
    print("=" * 60)
    print("LLM-AS-A-JUDGE RESULT")
    print("=" * 60)

    print()
    print("Overall score:")
    print(result.score)

    print()
    print("Correctness:")
    print(result.metadata["correctness"])

    print()
    print("Relevance:")
    print(result.metadata["relevance"])

    print()
    print("Clarity:")
    print(result.metadata["clarity"])

    print()
    print("Reason:")
    print(result.metadata["reason"])

    print()
    print("Judge model:")
    print(result.metadata["judge_model"])

    print()
    print("Judge latency:")
    print(
        result.metadata["judge_latency_ms"],
        "ms",
    )


if __name__ == "__main__":
    main()