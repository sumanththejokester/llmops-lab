from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

from app.core.config import settings
from app.models.gateway import ModelGateway


@dataclass(frozen=True)
class JudgeResult:
    answer_relevance: float
    faithfulness: float
    correctness: float
    reasoning: str = ""
    raw_response: str = ""

    def __post_init__(self) -> None:
        metrics = {
            "answer_relevance": self.answer_relevance,
            "faithfulness": self.faithfulness,
            "correctness": self.correctness,
        }

        for name, value in metrics.items():
            if not 0.0 <= value <= 1.0:
                raise ValueError(
                    f"{name} must be between 0.0 and 1.0."
                )


class RAGLLMJudge:
    """LLM-as-a-judge for RAG generation quality."""

    DEFAULT_MODEL = settings.default_model
    DEFAULT_PROVIDER = settings.default_provider

    def __init__(
        self,
        gateway: ModelGateway,
        provider: str = DEFAULT_PROVIDER,
        model: str = DEFAULT_MODEL,
        temperature: float = 0.0,
        max_tokens: int = 500,
    ) -> None:
        self.gateway = gateway
        self.provider = provider
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens

    def build_prompt(
        self,
        question: str,
        answer: str,
        context: list[str],
        expected_answer: str,
    ) -> str:
        context_text = "\n".join(
            f"{index}. {chunk}"
            for index, chunk in enumerate(context, start=1)
        )

        return f"""You are evaluating one RAG answer.

QUESTION:
{question}

RETRIEVED CONTEXT:
{context_text}

EXPECTED ANSWER:
{expected_answer}

GENERATED ANSWER:
{answer}

Give each score as a number from 0.0 to 1.0.

SCORING GUIDE:

answer_relevance:
0.0 = completely unrelated
0.25 = mostly unrelated
0.5 = partially answers the question
0.75 = directly answers the question
1.0 = directly and completely answers the question

faithfulness:
0.0 = unsupported by the context
0.25 = mostly unsupported
0.5 = partially supported
0.75 = well supported by the context
1.0 = completely supported by the context

correctness:
0.0 = completely incorrect
0.25 = mostly incorrect
0.5 = partially correct
0.75 = mostly correct
1.0 = fully correct

Evaluate the GENERATED ANSWER against the QUESTION, CONTEXT, and EXPECTED ANSWER.

Return ONLY this JSON object:

{{"answer_relevance":0.0,"faithfulness":0.0,"correctness":0.0}}
"""

    def evaluate(
        self,
        question: str,
        answer: str,
        context: list[str],
        expected_answer: str,
    ) -> JudgeResult:
        prompt = self.build_prompt(
            question=question,
            answer=answer,
            context=context,
            expected_answer=expected_answer,
        )

        result = self.gateway.generate(
            prompt=prompt,
            provider=self.provider,
            model=self.model,
            temperature=self.temperature,
            num_predict=self.max_tokens,
            think=False,
            format="json",
        )

        raw_response = result.text.strip()

        parsed = self._parse_response(raw_response)

        return JudgeResult(
            answer_relevance=parsed["answer_relevance"],
            faithfulness=parsed["faithfulness"],
            correctness=parsed["correctness"],
            reasoning=parsed.get("reasoning", ""),
            raw_response=raw_response,
        )

    @staticmethod
    def _parse_response(response: str) -> dict[str, Any]:
        cleaned = response.strip()

        # Remove markdown fences.
        cleaned = re.sub(
            r"^```(?:json)?\s*",
            "",
            cleaned,
            flags=re.IGNORECASE,
        )

        cleaned = re.sub(
            r"\s*```$",
            "",
            cleaned,
        )

        # First try the complete response.
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            # Then try to find a JSON object inside the response.
            match = re.search(
                r"\{.*\}",
                cleaned,
                flags=re.DOTALL,
            )

            if not match:
                raise ValueError(
                    "LLM judge did not return valid JSON."
                )

            try:
                data = json.loads(match.group(0))
            except json.JSONDecodeError as exc:
                raise ValueError(
                    "LLM judge returned malformed JSON."
                ) from exc

        if not isinstance(data, dict):
            raise ValueError(
                "LLM judge response must be a JSON object."
            )

        required_fields = {
            "answer_relevance",
            "faithfulness",
            "correctness",
        }

        missing = required_fields - data.keys()

        if missing:
            raise ValueError(
                "LLM judge response is missing fields: "
                f"{sorted(missing)}"
            )

        try:
            parsed: dict[str, Any] = {
                "answer_relevance": float(
                    data["answer_relevance"]
                ),
                "faithfulness": float(
                    data["faithfulness"]
                ),
                "correctness": float(
                    data["correctness"]
                ),
                "reasoning": str(
                    data.get("reasoning", "")
                ),
            }
        except (TypeError, ValueError) as exc:
            raise ValueError(
                "LLM judge returned non-numeric scores."
            ) from exc

        for name in required_fields:
            value = parsed[name]

            if not 0.0 <= value <= 1.0:
                raise ValueError(
                    f"{name} must be between 0.0 and 1.0."
                )

        return parsed
