import mlflow

from app.tracking.mlflow_tracker import (
    MLflowExperimentTracker,
)


def test_start_experiment():
    tracker = MLflowExperimentTracker(
        experiment_name="llmops-test"
    )

    experiment = tracker.start_experiment(
        name="test-experiment",
        experiment_type="benchmark",
        model="qwen3:4b",
        provider="ollama",
        dataset_id="test-dataset",
        dataset_version="1.0.0",
    )

    assert experiment.experiment_id
    assert experiment.name == "test-experiment"
    assert experiment.experiment_type == "benchmark"
    assert experiment.model == "qwen3:4b"
    assert experiment.provider == "ollama"


def test_log_parameters():
    tracker = MLflowExperimentTracker(
        experiment_name="llmops-test"
    )

    experiment = tracker.start_experiment(
        name="parameter-test",
        experiment_type="prompt",
    )

    tracker.log_parameters(
        experiment.experiment_id,
        {
            "temperature": 0.0,
            "prompt_variant_count": 3,
        },
    )

    record = tracker.get_experiment(
        experiment.experiment_id
    )

    assert record.parameters == {
        "temperature": 0.0,
        "prompt_variant_count": 3,
    }

    run = mlflow.get_run(
        experiment.experiment_id
    )

    assert run.data.params["temperature"] == "0.0"
    assert run.data.params["prompt_variant_count"] == "3"


def test_log_metrics():
    tracker = MLflowExperimentTracker(
        experiment_name="llmops-test"
    )

    experiment = tracker.start_experiment(
        name="metric-test",
        experiment_type="benchmark",
    )

    tracker.log_metrics(
        experiment.experiment_id,
        {
            "average_score": 0.92,
            "pass_rate": 0.8,
        },
    )

    record = tracker.get_experiment(
        experiment.experiment_id
    )

    assert record.metrics == {
        "average_score": 0.92,
        "pass_rate": 0.8,
    }

    run = mlflow.get_run(
        experiment.experiment_id
    )

    assert run.data.metrics["average_score"] == 0.92
    assert run.data.metrics["pass_rate"] == 0.8


def test_finish_experiment():
    tracker = MLflowExperimentTracker(
        experiment_name="llmops-test"
    )

    experiment = tracker.start_experiment(
        name="finish-test",
        experiment_type="benchmark",
    )

    finished = tracker.finish_experiment(
        experiment.experiment_id,
        status="success",
    )

    assert finished.status == "success"
    assert finished.ended_at is not None

    run = mlflow.get_run(
        experiment.experiment_id
    )

    assert run.data.tags["llmops_status"] == "success"


def test_list_experiments():
    tracker = MLflowExperimentTracker(
        experiment_name="llmops-test"
    )

    benchmark = tracker.start_experiment(
        name="benchmark-test",
        experiment_type="benchmark",
    )

    tracker.start_experiment(
        name="prompt-test",
        experiment_type="prompt",
    )

    all_experiments = tracker.list_experiments()

    assert len(all_experiments) == 2

    benchmark_experiments = (
        tracker.list_experiments(
            experiment_type="benchmark"
        )
    )

    assert len(benchmark_experiments) == 1
    assert (
        benchmark_experiments[0].experiment_id
        == benchmark.experiment_id
    )


def test_unknown_experiment_raises_key_error():
    tracker = MLflowExperimentTracker(
        experiment_name="llmops-test"
    )

    try:
        tracker.get_experiment("does-not-exist")
        assert False
    except KeyError:
        assert True