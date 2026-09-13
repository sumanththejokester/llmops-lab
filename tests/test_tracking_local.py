from app.tracking.local import LocalExperimentTracker


def test_start_experiment(tmp_path):
    tracker = LocalExperimentTracker(
        str(tmp_path / "tracking.jsonl")
    )

    record = tracker.start_experiment(
        name="test-experiment",
        experiment_type="benchmark",
        model="qwen3:4b",
        provider="ollama",
    )

    assert record.name == "test-experiment"
    assert record.experiment_type == "benchmark"
    assert record.model == "qwen3:4b"
    assert record.provider == "ollama"
    assert record.status == "running"


def test_log_parameters(tmp_path):
    tracker = LocalExperimentTracker(
        str(tmp_path / "tracking.jsonl")
    )

    record = tracker.start_experiment(
        name="test",
        experiment_type="benchmark",
    )

    tracker.log_parameters(
        record.experiment_id,
        {
            "temperature": 0.0,
            "num_predict": 128,
        },
    )

    assert record.parameters["temperature"] == 0.0
    assert record.parameters["num_predict"] == 128


def test_log_metrics(tmp_path):
    tracker = LocalExperimentTracker(
        str(tmp_path / "tracking.jsonl")
    )

    record = tracker.start_experiment(
        name="test",
        experiment_type="benchmark",
    )

    tracker.log_metrics(
        record.experiment_id,
        {
            "average_score": 0.92,
            "pass_rate": 0.9,
        },
    )

    assert record.metrics["average_score"] == 0.92
    assert record.metrics["pass_rate"] == 0.9


def test_log_artifact(tmp_path):
    tracker = LocalExperimentTracker(
        str(tmp_path / "tracking.jsonl")
    )

    record = tracker.start_experiment(
        name="test",
        experiment_type="benchmark",
    )

    tracker.log_artifact(
        record.experiment_id,
        "reports/benchmark.json",
    )

    tracker.log_artifact(
        record.experiment_id,
        "reports/benchmark.json",
    )

    assert record.artifacts == ["reports/benchmark.json"]


def test_finish_experiment(tmp_path):
    tracker = LocalExperimentTracker(
        str(tmp_path / "tracking.jsonl")
    )

    record = tracker.start_experiment(
        name="test",
        experiment_type="benchmark",
    )

    finished = tracker.finish_experiment(
        record.experiment_id,
        status="success",
    )

    assert finished.status == "success"
    assert finished.ended_at is not None


def test_unknown_experiment_raises(tmp_path):
    tracker = LocalExperimentTracker(
        str(tmp_path / "tracking.jsonl")
    )

    try:
        tracker.log_metrics(
            "does-not-exist",
            {"score": 1.0},
        )
        assert False
    except KeyError:
        pass


def test_tracking_is_persisted(tmp_path):
    log_path = tmp_path / "tracking.jsonl"

    tracker = LocalExperimentTracker(str(log_path))

    record = tracker.start_experiment(
        name="persist-test",
        experiment_type="prompt",
    )

    tracker.log_metrics(
        record.experiment_id,
        {"score": 0.95},
    )

    tracker.finish_experiment(record.experiment_id)

    assert log_path.exists()

    lines = log_path.read_text(
        encoding="utf-8"
    ).splitlines()

    assert len(lines) == 3

    assert '"name": "persist-test"' in lines[0]
    assert '"score": 0.95' in lines[1]
    assert '"status": "success"' in lines[2]

def test_get_experiment(tmp_path):
    tracker = LocalExperimentTracker(
        str(tmp_path / "tracking.jsonl")
    )

    record = tracker.start_experiment(
        name="get-test",
        experiment_type="benchmark",
    )

    found = tracker.get_experiment(
        record.experiment_id
    )

    assert found is record
    assert found.name == "get-test"


def test_get_unknown_experiment_raises(tmp_path):
    tracker = LocalExperimentTracker(
        str(tmp_path / "tracking.jsonl")
    )

    try:
        tracker.get_experiment("does-not-exist")
        assert False
    except KeyError:
        pass


def test_list_experiments(tmp_path):
    tracker = LocalExperimentTracker(
        str(tmp_path / "tracking.jsonl")
    )

    tracker.start_experiment(
        name="benchmark-1",
        experiment_type="benchmark",
    )

    tracker.start_experiment(
        name="prompt-1",
        experiment_type="prompt",
    )

    experiments = tracker.list_experiments()

    assert len(experiments) == 2


def test_list_experiments_by_type(tmp_path):
    tracker = LocalExperimentTracker(
        str(tmp_path / "tracking.jsonl")
    )

    tracker.start_experiment(
        name="benchmark-1",
        experiment_type="benchmark",
    )

    tracker.start_experiment(
        name="prompt-1",
        experiment_type="prompt",
    )

    tracker.start_experiment(
        name="benchmark-2",
        experiment_type="benchmark",
    )

    benchmarks = tracker.list_experiments(
        experiment_type="benchmark"
    )

    assert len(benchmarks) == 2
    assert all(
        experiment.experiment_type == "benchmark"
        for experiment in benchmarks
    )

def test_tracker_reloads_experiment_from_disk(tmp_path):
    log_path = tmp_path / "tracking.jsonl"

    tracker = LocalExperimentTracker(
        log_path=str(log_path)
    )

    experiment = tracker.start_experiment(
        name="reload-test",
        experiment_type="benchmark",
    )

    tracker.log_parameters(
        experiment.experiment_id,
        {"temperature": 0.0},
    )

    tracker.log_metrics(
        experiment.experiment_id,
        {"average_score": 0.95},
    )

    tracker.log_artifact(
        experiment.experiment_id,
        "results.json",
    )

    tracker.finish_experiment(
        experiment.experiment_id,
        status="success",
    )

    # Simulate a completely new process.
    reloaded_tracker = LocalExperimentTracker(
        log_path=str(log_path)
    )

    reloaded = reloaded_tracker.get_experiment(
        experiment.experiment_id
    )

    assert reloaded.name == "reload-test"
    assert reloaded.experiment_type == "benchmark"
    assert reloaded.parameters == {
        "temperature": 0.0
    }
    assert reloaded.metrics == {
        "average_score": 0.95
    }
    assert reloaded.artifacts == [
        "results.json"
    ]
    assert reloaded.status == "success"
    assert reloaded.ended_at is not None

    assert len(
        reloaded_tracker.list_experiments()
    ) == 1
