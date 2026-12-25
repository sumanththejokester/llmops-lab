import json
from typing import Any, Iterator

from app.models.errors import InvalidProviderResponseError
from app.models.streaming import GenerationStreamEvent


def iter_openai_sse(response: Any) -> Iterator[GenerationStreamEvent]:
    """Parse OpenAI-compatible SSE data lines without assuming optional fields."""
    actual_model = None
    last_usage = None
    last_finish_reason = None
    for line in response.iter_lines():
        if isinstance(line, bytes):
            line = line.decode("utf-8", errors="replace")
        if not isinstance(line, str) or not line.startswith("data:"):
            continue
        payload = line[5:].strip()
        if payload == "[DONE]":
            yield GenerationStreamEvent(
                type="completed",
                finish_reason=last_finish_reason or "stop",
                metadata={"actual_model": actual_model, "usage": last_usage},
            )
            return
        try:
            data = json.loads(payload)
        except json.JSONDecodeError as exc:
            raise InvalidProviderResponseError("Provider returned malformed streaming JSON.") from exc
        if isinstance(data.get("model"), str):
            actual_model = data["model"]
        usage = data.get("usage")
        if isinstance(usage, dict):
            details = usage.get("completion_tokens_details") or {}
            last_usage = {
                "prompt_tokens": usage.get("prompt_tokens"),
                "completion_tokens": usage.get("completion_tokens"),
                "total_tokens": usage.get("total_tokens"),
                "reasoning_tokens": details.get("reasoning_tokens"),
            }
            yield GenerationStreamEvent(type="usage", usage=last_usage, metadata={"actual_model": actual_model})
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            continue
        choice = choices[0] or {}
        delta = choice.get("delta") or {}
        content = delta.get("content")
        reasoning = delta.get("reasoning_content") or delta.get("reasoning")
        if isinstance(reasoning, str) and reasoning:
            yield GenerationStreamEvent(type="reasoning_delta", reasoning=reasoning)
        if isinstance(content, str) and content:
            yield GenerationStreamEvent(type="text_delta", text=content)
        finish = choice.get("finish_reason")
        if finish:
            last_finish_reason = finish
            yield GenerationStreamEvent(
                type="completed",
                finish_reason=finish,
                metadata={"actual_model": actual_model, "usage": last_usage},
            )
