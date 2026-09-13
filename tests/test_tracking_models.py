from app.tracking.models import ExperimentRecord
from datetime import datetime, timezone

from app.tracking.models import ExperimentRecord

def test_experiment_record_defaults():

    record = ExperimentRecord(
        experiment_id="experiment-1",
        name="prompt-comparison",
        experiment_type="prompt",
    )

    assert (
        record.experiment_id
        == "experiment-1"
    )

    assert (
        record.name
        == "prompt-comparison"
    )

    assert (
        record.experiment_type
        == "prompt"
    )

    assert record.started_at is not None
    assert record.ended_at is None

    assert record.status == "running"

    assert record.parameters == {}
    assert record.metrics == {}
    assert record.artifacts == []


def test_experiment_record_finish():

    record = ExperimentRecord(
        experiment_id="experiment-1",
        name="benchmark",
        experiment_type="benchmark",
    )

    before = datetime.now(timezone.utc)

    record.finish()

    after = datetime.now(timezone.utc)

    assert record.status == "success"

    assert record.ended_at is not None

    assert before <= record.ended_at <= after


def test_experiment_record_can_store_tracking_data():

    record = ExperimentRecord(
        experiment_id="experiment-2",
        name="model-comparison",
        experiment_type="benchmark",
        model="qwen3:4b",
        provider="ollama",
        dataset_id="capital-qa",
        dataset_version="1.0.0",
        parameters={
            "temperature": 0.0,
            "num_predict": 128,
        },
        metrics={
            "average_score": 0.92,
            "pass_rate": 0.90,
            "average_latency_ms": 150.0,
        },
        artifacts=[
            "benchmark.json",
            "comparison.json",
        ],
        metadata={
            "environment": "local",
        },
    )

    assert record.model == "qwen3:4b"
    assert record.provider == "ollama"

    assert (
        record.dataset_id
        == "capital-qa"
    )

    assert (
        record.dataset_version
        == "1.0.0"
    )

    assert (
        record.parameters["temperature"]
        == 0.0
    )

    assert (
        record.metrics["average_score"]
        == 0.92
    )

    assert (
        "benchmark.json"
        in record.artifacts
    )

    assert (
        record.metadata["environment"]
        == "local"
    )