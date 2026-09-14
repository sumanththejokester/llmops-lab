from app.dashboard.data import load_recent_runs, load_runs
from app.dashboard.data import normalize_run

def test_load_runs():
    runs = load_runs()

    assert len(runs) > 0
    assert "run_id" in runs[0]
    assert "started_at" in runs[0]


def test_load_recent_runs_limit():
    runs = load_recent_runs(limit=2)

    assert len(runs) <= 2


def test_load_runs_missing_file(tmp_path):
    missing_file = tmp_path / "missing.jsonl"

    runs = load_runs(missing_file)

    assert runs == []
    
def test_normalize_run():
    run = {
        "run_id": "abc123",
        "trace_id": "trace123",
        "started_at": "2026-09-14T00:00:00+00:00",
        "status": "success",
        "prompt": "hello",
        "result": {
            "text": "hello back",
            "model": "qwen3:4b",
            "provider": "ollama",
            "latency_ms": 1500,
            "prompt_tokens": 5,
            "completion_tokens": 10,
            "eval_duration_ms": 1000,
        },
    }

    normalized = normalize_run(run)

    assert normalized["run_id"] == "abc123"
    assert normalized["model"] == "qwen3:4b"
    assert normalized["provider"] == "ollama"
    assert normalized["latency_ms"] == 1500
    assert normalized["prompt_tokens"] == 5
    assert normalized["completion_tokens"] == 10
    assert normalized["tokens_per_second"] == 10
    
def test_normalize_run_with_none_metadata():
    run = {
        "run_id": "legacy123",
        "status": "success",
        "metadata": None,
        "result": {
            "text": "hello",
            "model": "qwen3:4b",
            "provider": "ollama",
        },
    }

    normalized = normalize_run(run)

    assert normalized["trace"] is None
    assert normalized["model"] == "qwen3:4b"