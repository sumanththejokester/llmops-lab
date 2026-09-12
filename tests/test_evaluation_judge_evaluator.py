from dataclasses import dataclass

from app.evaluation.judge.evaluator import (
    LLMJudgeEvaluator,
)
from app.evaluation.judge.config import JudgeConfig


@dataclass
class FakeGenerationResult:
    text: str
    model: str = "fake-judge"
    provider: str = "fake"
    latency_ms: float = 10.0
    prompt_tokens: int = 100
    completion_tokens: int = 50
    eval_duration_ms: float = 5000.0

    @property
    def tokens_per_second(self) -> float:
        return self.completion_tokens / (
            self.eval_duration_ms / 1000
        )

class FakeGateway:

    def __init__(
        self,
        response: str,
    ):
        self.response = response

        self.calls = []

    def generate(
        self,
        prompt: str,
        model: str | None = None,
        provider: str | None = None,
        **kwargs,
    ):
        self.calls.append(
            {
                "prompt": prompt,
                "model": model,
                "provider": provider,
                "kwargs": kwargs,
            }
        )

        return FakeGenerationResult(
            text=self.response,
            model=model or "fake-judge",
            provider=provider or "fake",
        )


def test_llm_judge_evaluator():

    gateway = FakeGateway(
        response="""
        {
            "correctness": 0.9,
            "relevance": 0.8,
            "clarity": 1.0,
            "reason": "The answer is correct and clear."
        }
        """
    )

    evaluator = LLMJudgeEvaluator(
        gateway=gateway,
        model="fake-judge",
        provider="fake",
        config=JudgeConfig(
            temperature=0.0,
            num_predict=512,
            think=False,
        ),
    )

    result = evaluator.evaluate(
        input_text="What is the capital of France?",
        output="Paris is the capital of France.",
        expected_output="Paris",
    )

    assert result.name == "llm_judge"

    assert result.score == 0.9

    assert result.metadata["correctness"] == 0.9
    assert result.metadata["relevance"] == 0.8
    assert result.metadata["clarity"] == 1.0

    assert (
        result.metadata["reason"]
        == "The answer is correct and clear."
    )

    assert (
        result.metadata["judge_model"]
        == "fake-judge"
    )

    assert (
        result.metadata["judge_provider"]
        == "fake"
    )

    assert len(gateway.calls) == 1

    assert (
        gateway.calls[0]["kwargs"]["options"]["temperature"]
        == 0.0
    )

    assert (
        gateway.calls[0]["kwargs"]["options"]["num_predict"]
        == 512
    )
    
    assert (
        gateway.calls[0]["kwargs"]["think"]
        is False
    )

    schema = gateway.calls[0]["kwargs"]["format"]

    assert schema["type"] == "object"

    assert (
        "correctness"
        in schema["properties"]
    )

    assert (
        "relevance"
        in schema["properties"]
    )

    assert (
        "clarity"
        in schema["properties"]
    )

    assert (
        "reason"
        in schema["properties"]
    )

def test_llm_judge_sends_expected_information():

    gateway = FakeGateway(
        response="""
        {
            "correctness": 1.0,
            "relevance": 1.0,
            "clarity": 1.0,
            "reason": "Excellent."
        }
        """
    )

    evaluator = LLMJudgeEvaluator(
        gateway=gateway,
    )

    evaluator.evaluate(
        input_text="What is 2 + 2?",
        output="4",
        expected_output="4",
    )

    prompt = gateway.calls[0]["prompt"]

    assert "What is 2 + 2?" in prompt
    assert "4" in prompt
    assert "EXPECTED ANSWER" in prompt
    assert "Return only the required JSON" in prompt