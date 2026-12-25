import time
from datetime import datetime, timezone

import ollama

from app.core.config import settings
from app.models.provider import ModelProvider
from app.models.result import GenerationResult
from app.models.errors import InvalidProviderResponseError
from app.models.options import normalize_generation_options, reject_unsupported
from app.models.streaming import GenerationStreamEvent


class OllamaProvider(ModelProvider):
    def __init__(self):
        self.client = ollama.Client(host=settings.ollama_host)

    @staticmethod
    def _strip_reasoning(text: str | None) -> str:
        """Remove Qwen-style reasoning blocks from chat output."""
        if not isinstance(text, str):
            return ""

        stripped = text.strip()

        if "</think>" in stripped:
            stripped = stripped.split("</think>", 1)[1].strip()
        elif "<think>" in stripped and "</think>" not in stripped:
            stripped = stripped.split("<think>", 1)[0].strip()

        return stripped

    def generate(
        self,
        prompt: str,
        model: str,
        **kwargs,
    ) -> GenerationResult:
        start_time = time.perf_counter()

        normalized = normalize_generation_options(kwargs)
        options = normalized.pop("options", {}).copy()
        think = normalized.pop("think", None)

        option_names = {
            "temperature",
            "num_predict",
            "top_k",
            "top_p",
            "min_p",
            "seed",
            "repeat_penalty",
            "repeat_last_n",
            "num_ctx",
            "num_batch",
            "num_gpu",
        }

        supported = option_names | {"max_tokens", "response_format", "options"}
        reject_unsupported(normalized, supported, "Ollama")

        if "max_tokens" in normalized:
            options["num_predict"] = normalized.pop("max_tokens")

        if "response_format" in normalized:
            response_format = normalized.pop("response_format")
            if response_format not in ("json", {"type": "json"}):
                raise ValueError("Ollama response_format must request JSON.")
            normalized["format"] = "json"

        for name in option_names:
            if name in normalized:
                options[name] = normalized.pop(name)

        request_kwargs = dict(normalized)
        if think is not None:
            request_kwargs["think"] = think

        response = self.client.chat(
            model=model,
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            options=options,
            **request_kwargs,
        )

        end_time = time.perf_counter()

        latency_ms = (end_time - start_time) * 1000
        cleaned_text = self._strip_reasoning(response.message.content)
        if not cleaned_text:
            raise InvalidProviderResponseError("Ollama returned an empty generation.")

        return GenerationResult(
            text=cleaned_text,
            model=model,
            provider="ollama",
            latency_ms=latency_ms,
            prompt_tokens=response.prompt_eval_count,
            completion_tokens=response.eval_count,
            total_tokens=(
                response.prompt_eval_count + response.eval_count
                if response.prompt_eval_count is not None and response.eval_count is not None
                else None
            ),
            requested_model=model,
            actual_model=getattr(response, "model", None),
            load_duration_ms=(
                response.load_duration / 1_000_000
                if response.load_duration is not None
                else None
            ),
            prompt_eval_duration_ms=(
                response.prompt_eval_duration / 1_000_000
                if response.prompt_eval_duration is not None
                else None
            ),
            eval_duration_ms=(
                response.eval_duration / 1_000_000
                if response.eval_duration is not None
                else None
            ),
            timestamp=datetime.now(timezone.utc),
        )

    def stream(self, prompt: str, model: str, **kwargs):
        normalized = normalize_generation_options(kwargs)
        normalized.pop("timeout", None)
        options = normalized.pop("options", {}).copy()
        think = normalized.pop("think", None)
        option_names = {"temperature", "num_predict", "top_k", "top_p", "min_p", "seed", "repeat_penalty", "repeat_last_n", "num_ctx", "num_batch", "num_gpu"}
        supported = option_names | {"max_tokens", "response_format", "options"}
        reject_unsupported(normalized, supported, "Ollama")
        if "max_tokens" in normalized:
            options["num_predict"] = normalized.pop("max_tokens")
        if "response_format" in normalized:
            response_format = normalized.pop("response_format")
            if response_format not in ("json", {"type": "json"}):
                raise ValueError("Ollama response_format must request JSON.")
            normalized["format"] = "json"
        for name in option_names:
            if name in normalized:
                options[name] = normalized.pop(name)
        request_kwargs = dict(normalized)
        if think is not None:
            request_kwargs["think"] = think
        yield GenerationStreamEvent(type="started", metadata={"provider": "ollama", "requested_model": model})
        response = self.client.chat(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            options=options,
            stream=True,
            **request_kwargs,
        )
        last_usage = None
        finish_reason = None
        for chunk in response:
            message = getattr(chunk, "message", None)
            if message is None and isinstance(chunk, dict):
                message = chunk.get("message", {})
            content = getattr(message, "content", None) if message is not None else None
            thinking = getattr(message, "thinking", None) if message is not None else None
            if isinstance(message, dict):
                content = message.get("content")
                thinking = message.get("thinking")
            if isinstance(thinking, str) and thinking:
                yield GenerationStreamEvent(type="reasoning_delta", reasoning=thinking)
            if isinstance(content, str) and content:
                yield GenerationStreamEvent(type="text_delta", text=content)
            prompt_tokens = getattr(chunk, "prompt_eval_count", None)
            completion_tokens = getattr(chunk, "eval_count", None)
            if isinstance(chunk, dict):
                prompt_tokens = chunk.get("prompt_eval_count", prompt_tokens)
                completion_tokens = chunk.get("eval_count", completion_tokens)
            if prompt_tokens is not None or completion_tokens is not None:
                last_usage = {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens,
                              "total_tokens": (prompt_tokens + completion_tokens if prompt_tokens is not None and completion_tokens is not None else None),
                              "reasoning_tokens": None}
            finish_reason = getattr(chunk, "done_reason", None) or (chunk.get("done_reason") if isinstance(chunk, dict) else None) or finish_reason
        if last_usage:
            yield GenerationStreamEvent(type="usage", usage=last_usage, metadata={"actual_model": model})
        yield GenerationStreamEvent(
            type="completed",
            finish_reason=finish_reason or "stop",
            metadata={"actual_model": model, "usage": last_usage},
        )
