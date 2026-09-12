import json
from pathlib import Path

import pytest

from app.core.run_logger import RunLogger
from app.models.result import GenerationResult
from app.models.gateway import (
    GatewayResult,
    ModelGateway,
)

class FakeProvider:

    def generate(
        self,
        prompt: str,
        model: str,
        **kwargs,
    ) -> GenerationResult:

        return GenerationResult(
            text="fake response",
            model=model,
            provider="fake",
            latency_ms=25.0,
            prompt_tokens=10,
            completion_tokens=20,
            eval_duration_ms=2000.0,
        )


class FailingProvider:

    def generate(
        self,
        prompt: str,
        model: str,
        **kwargs,
    ) -> GenerationResult:

        raise RuntimeError(
            "fake provider failure"
        )


def test_unsupported_provider_raises_error():
    gateway = ModelGateway()

    with pytest.raises(
        ValueError,
        match="Unsupported provider",
    ):
        gateway.generate(
            prompt="hello",
            model="qwen3:4b",
            provider="does-not-exist",
        )


def test_unsupported_provider_creates_failed_run(
    tmp_path: Path,
):
    log_path = tmp_path / "runs.jsonl"

    gateway = ModelGateway(
        run_logger=RunLogger(str(log_path))
    )

    with pytest.raises(
        ValueError,
        match="Unsupported provider",
    ):
        gateway.generate(
            prompt="hello",
            model="qwen3:4b",
            provider="does-not-exist",
        )

    assert log_path.exists()

    lines = log_path.read_text(
        encoding="utf-8"
    ).splitlines()

    assert len(lines) == 1

    run = json.loads(lines[0])

    assert run["status"] == "error"
    assert run["error"] == (
        "Unsupported provider: does-not-exist"
    )

    assert run["run_id"]
    assert run["trace_id"]

    assert run["metadata"]["trace"]["status"] == "error"

    spans = run["metadata"]["trace"]["spans"]

    assert len(spans) == 1
    assert spans[0]["name"] == "model_generation"
    assert spans[0]["status"] == "error"
    events = run["metadata"]["trace"]["events"]

    assert len(events) == 2

    assert events[0]["name"] == "model.request"
    assert events[1]["name"] == "model.error"

    assert (
        events[1]["metadata"]["error"]
        == "Unsupported provider: does-not-exist"
    )


def test_successful_generation_creates_model_span(
    tmp_path: Path,
):
    log_path = tmp_path / "runs.jsonl"

    gateway = ModelGateway(
        run_logger=RunLogger(str(log_path))
    )

    gateway.providers["fake"] = FakeProvider()

    result = gateway.generate(
        prompt="hello",
        model="fake-model",
        provider="fake",
    )

    assert result.text == "fake response"

    lines = log_path.read_text(
        encoding="utf-8"
    ).splitlines()

    assert len(lines) == 1

    run = json.loads(lines[0])

    assert run["status"] == "success"

    trace = run["metadata"]["trace"]

    assert trace["status"] == "success"

    spans = trace["spans"]

    assert len(spans) == 1

    span = spans[0]

    assert span["name"] == "model_generation"
    assert span["status"] == "success"

    assert span["metadata"]["provider"] == "fake"
    assert span["metadata"]["model"] == "fake-model"

    assert span["metadata"]["latency_ms"] == 25.0
    assert span["metadata"]["prompt_tokens"] == 10
    assert span["metadata"]["completion_tokens"] == 20
    assert span["metadata"]["tokens_per_second"] == 10.0
    events = trace["events"]

    assert len(events) == 2

    assert events[0]["name"] == "model.request"
    assert events[1]["name"] == "model.response"

    assert events[0]["metadata"]["model"] == "fake-model"
    assert events[1]["metadata"]["completion_tokens"] == 20

def test_generate_with_context(
    tmp_path: Path,
):
    log_path = tmp_path / "runs.jsonl"

    gateway = ModelGateway(
        run_logger=RunLogger(str(log_path))
    )

    gateway.providers["fake"] = FakeProvider()

    result = gateway.generate_with_context(
        prompt="hello",
        model="fake-model",
        provider="fake",
    )

    assert isinstance(
        result,
        GatewayResult,
    )

    assert result.run_id
    assert result.trace_id

    assert result.generation is not None
    assert result.generation.text == "fake response"

    assert result.generation.model == "fake-model"
    assert result.generation.provider == "fake"

def test_provider_failure_creates_failed_span(
    tmp_path: Path,
):
    log_path = tmp_path / "runs.jsonl"

    gateway = ModelGateway(
        run_logger=RunLogger(str(log_path))
    )

    gateway.providers["failing"] = FailingProvider()

    with pytest.raises(
        RuntimeError,
        match="fake provider failure",
    ):
        gateway.generate(
            prompt="hello",
            model="fake-model",
            provider="failing",
        )

    lines = log_path.read_text(
        encoding="utf-8"
    ).splitlines()

    assert len(lines) == 1

    run = json.loads(lines[0])

    assert run["status"] == "error"

    trace = run["metadata"]["trace"]

    assert trace["status"] == "error"

    span = trace["spans"][0]

    assert span["name"] == "model_generation"
    assert span["status"] == "error"
    assert span["metadata"]["error"] == (
        "fake provider failure"
    )
    events = run["metadata"]["trace"]["events"]

    assert len(events) == 2

    assert events[0]["name"] == "model.request"
    assert events[1]["name"] == "model.error"

    assert (
        events[1]["metadata"]["error"]
        == "fake provider failure"
    )
    