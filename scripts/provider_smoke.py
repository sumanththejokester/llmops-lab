"""Opt-in, free-eligibility-gated provider smoke test.

This script is intentionally not part of the deterministic test suite. It makes
one small request only after the operator explicitly enables it and attests that
the account/model has verified zero-cost eligibility.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import settings
from app.models.catalog import build_model_catalog
from app.models.factory import build_model_gateway


def _required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise SystemExit(f"Missing required environment variable: {name}")
    return value


def main() -> int:
    if os.getenv("LLMOPS_LIVE_PROVIDER_TEST", "").strip().lower() not in {
        "1",
        "true",
        "yes",
    }:
        raise SystemExit(
            "Live tests are disabled. Set LLMOPS_LIVE_PROVIDER_TEST=true "
            "only for an explicitly authorized smoke test."
        )

    provider = _required_env("LLMOPS_SMOKE_PROVIDER").lower()
    model = _required_env("LLMOPS_SMOKE_MODEL")
    if provider not in {"groq", "openrouter"}:
        raise SystemExit("This script is for hosted Groq/OpenRouter verification only.")

    key = settings.groq_api_key if provider == "groq" else settings.openrouter_api_key
    if not key:
        raise SystemExit(f"Missing {provider.upper()}_API_KEY; no request was made.")

    verified = (
        settings.groq_free_eligibility_verified
        if provider == "groq"
        else settings.openrouter_free_eligibility_verified
    )
    if not verified:
        raise SystemExit(
            f"{provider} free eligibility is not verified; no request was made. "
            "Set the provider verification flag only after checking account entitlement."
        )

    spec = build_model_catalog().get(provider, model)
    if not spec.enabled:
        raise SystemExit(f"{provider}/{model} is not enabled in the model catalog.")

    gateway = build_model_gateway()
    started = time.perf_counter()
    result = gateway.generate(
        "Reply with exactly: LLMOPS_SMOKE_OK",
        provider=provider,
        model=model,
        temperature=0,
        max_tokens=16,
        timeout=20,
    )
    elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
    print({
        "provider": result.provider,
        "requested_model": model,
        "actual_model": result.actual_model or result.model,
        "latency_ms": result.latency_ms or elapsed_ms,
        "prompt_tokens": result.prompt_tokens,
        "completion_tokens": result.completion_tokens,
        "finish_reason": result.finish_reason,
        "text_present": bool(result.text.strip()),
    })
    return 0


if __name__ == "__main__":
    sys.exit(main())
