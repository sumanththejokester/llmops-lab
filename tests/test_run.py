from datetime import datetime, timezone

from app.core.ids import generate_run_id
from app.core.run import RunRecord
from app.models.result import GenerationResult


def test_generate_run_id_is_unique():
    first = generate_run_id()
    second = generate_run_id()

    assert first != second


def test_run_record_serializes():
    result = GenerationResult(
        text="hello",
        model="qwen3:4b",
        provider="ollama",
        latency_ms=100.0,
        prompt_tokens=5,
        completion_tokens=10,
        timestamp=datetime.now(timezone.utc),
    )

    run = RunRecord(
        run_id=generate_run_id(),
        trace_id=generate_run_id(),
        started_at=datetime.now(timezone.utc),
        prompt="hello",
        result=result,
    )

    data = run.to_dict()

    assert data["run_id"] == run.run_id
    assert data["trace_id"] == run.trace_id
    assert data["prompt"] == "hello"
    assert data["status"] == "success"
    assert data["result"]["model"] == "qwen3:4b"
    assert data["result"]["provider"] == "ollama"
    assert data["result"]["completion_tokens"] == 10