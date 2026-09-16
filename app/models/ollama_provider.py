import time
from datetime import datetime, timezone

import ollama

from app.core.config import settings
from app.models.provider import ModelProvider
from app.models.result import GenerationResult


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

        options = kwargs.pop("options", {}).copy()
        think = kwargs.pop("think", None)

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

        for name in option_names:
            if name in kwargs:
                options[name] = kwargs.pop(name)

        request_kwargs = dict(kwargs)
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

        return GenerationResult(
            text=cleaned_text,
            model=model,
            provider="ollama",
            latency_ms=latency_ms,
            prompt_tokens=response.prompt_eval_count,
            completion_tokens=response.eval_count,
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