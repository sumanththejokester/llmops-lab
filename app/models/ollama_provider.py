import time
from datetime import datetime, timezone

import ollama

from app.models.provider import ModelProvider
from app.models.result import GenerationResult


class OllamaProvider(ModelProvider):

    def generate(
        self,
        prompt: str,
        model: str,
        **kwargs,
    ) -> GenerationResult:

        start_time = time.perf_counter()

        response = ollama.chat(
            model=model,
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            **kwargs,
        )

        end_time = time.perf_counter()

        latency_ms = (end_time - start_time) * 1000

        return GenerationResult(
            text=response.message.content,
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