from app.evaluation.base import Evaluator
from app.evaluation.judge.parser import (
    JudgeResponseParser,
)
from app.evaluation.judge.prompt import (
    JUDGE_SYSTEM_PROMPT,
    build_judge_prompt,
)
from app.evaluation.result import MetricResult
from app.models.gateway import ModelGateway
from app.evaluation.judge.config import JudgeConfig


JUDGE_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "correctness": {
            "type": "number",
            "minimum": 0,
            "maximum": 1,
        },
        "relevance": {
            "type": "number",
            "minimum": 0,
            "maximum": 1,
        },
        "clarity": {
            "type": "number",
            "minimum": 0,
            "maximum": 1,
        },
        "reason": {
            "type": "string",
        },
    },
    "required": [
        "correctness",
        "relevance",
        "clarity",
        "reason",
    ],
}


class LLMJudgeEvaluator(Evaluator):

    def __init__(
        self,
        gateway: ModelGateway,
        model: str | None = None,
        provider: str | None = None,
        config: JudgeConfig | None = None,
    ):
        self.gateway = gateway
        self.model = model
        self.provider = provider

        self.config = config or JudgeConfig()
        self.parser = JudgeResponseParser()

    @property
    def name(self) -> str:
        return "llm_judge"

    def evaluate(
        self,
        input_text: str,
        output: str,
        expected_output: str | None = None,
    ) -> MetricResult:

        user_prompt = build_judge_prompt(
            input_text=input_text,
            output=output,
            expected_output=expected_output,
        )

        prompt = (
            JUDGE_SYSTEM_PROMPT
            + "\n\n"
            + user_prompt
        )

        result = self.gateway.generate(
            prompt=prompt,
            model=self.model,
            provider=self.provider,
            think=self.config.think,
            format=JUDGE_RESPONSE_SCHEMA,
            options={
                "temperature": self.config.temperature,
                "num_predict": self.config.num_predict,
            },
        )

        judge_result = self.parser.parse(
            result.text
        )

        return MetricResult(
            name=self.name,
            score=judge_result.score,
            metadata={
                "correctness": judge_result.correctness,
                "relevance": judge_result.relevance,
                "clarity": judge_result.clarity,
                "reason": judge_result.reason,
                "judge_model": result.model,
                "judge_provider": result.provider,
                "judge_latency_ms": result.latency_ms,
                "judge_prompt_tokens": result.prompt_tokens,
                "judge_completion_tokens": result.completion_tokens,
                "judge_tokens_per_second": result.tokens_per_second,
            },
        )