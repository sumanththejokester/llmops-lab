from app.datasets.dataset import Dataset
from app.datasets.models import DatasetExample
from app.regression.cli import (
    build_parser,
    build_regression_runner,
    dataset_to_regression_cases,
    main,
)


def test_dataset_examples_convert_to_regression_cases():
    dataset = Dataset(
        name="llmops_eval",
        version="1.0",
    )

    dataset.add_example(
        DatasetExample(
            input="Question 1",
            expected_output="Answer 1",
            metadata={
                "category": "conceptual",
            },
            tags=[
                "llmops",
                "basic",
            ],
        )
    )

    dataset.add_example(
        DatasetExample(
            input="Question 2",
            expected_output="Answer 2",
        )
    )

    cases = dataset_to_regression_cases(
        dataset
    )

    assert len(cases) == 2

    assert cases[0].case_id == (
        "llmops_eval-1.0-1"
    )
    assert cases[0].input == "Question 1"
    assert cases[0].expected_output == "Answer 1"
    assert cases[0].metadata["category"] == (
        "conceptual"
    )
    assert cases[0].metadata["tags"] == [
        "llmops",
        "basic",
    ]

    assert cases[1].case_id == (
        "llmops_eval-1.0-2"
    )
    assert cases[1].input == "Question 2"
    assert cases[1].expected_output == "Answer 2"


def test_empty_dataset_produces_empty_cases():
    dataset = Dataset(
        name="empty",
        version="1.0",
    )

    cases = dataset_to_regression_cases(
        dataset
    )

    assert cases == []


def test_dataset_without_expected_output_is_supported():
    dataset = Dataset(
        name="open_ended",
        version="1.0",
    )

    dataset.add_example(
        DatasetExample(
            input="Explain LLMOps."
        )
    )

    cases = dataset_to_regression_cases(
        dataset
    )

    assert len(cases) == 1
    assert cases[0].expected_output is None


def test_parser_requires_dataset():
    parser = build_parser()

    try:
        parser.parse_args([])
        assert False, "Expected parser to exit"
    except SystemExit as error:
        assert error.code == 2


def test_parser_accepts_dataset_and_version():
    parser = build_parser()

    args = parser.parse_args(
        [
            "--dataset",
            "llmops_eval",
            "--version",
            "1.0",
            "--baseline-path",
            "baseline.json",
        ]
    )

    assert args.dataset == "llmops_eval"
    assert args.version == "1.0"
    assert args.dataset_path == "data/datasets"
    assert args.baseline_path == "baseline.json"


def test_main_runs_regression(
    tmp_path,
    capsys,
    monkeypatch,
):
    dataset = Dataset(
        name="llmops_eval",
        version="1.0",
    )

    dataset.add_example(
        DatasetExample(
            input="Question",
            expected_output="Answer",
        )
    )

    from app.datasets.registry import DatasetRegistry

    registry = DatasetRegistry(
        base_path=str(tmp_path)
    )

    registry.register(dataset)

    class FakeReport:
        total_cases = 1
        passed_cases = 1
        failed_cases = 0
        pass_rate = 1.0
        passed = True

    class FakeResult:
        report = FakeReport()
        report_path = None
        exit_code = 0

    class FakeExecutor:
        def run(
            self,
            cases,
            model=None,
            provider=None,
        ):
            assert len(cases) == 1
            assert cases[0].input == "Question"
            assert cases[0].expected_output == "Answer"

            return FakeResult()

    monkeypatch.setattr(
        "app.regression.cli.build_regression_executor",
        lambda **kwargs: FakeExecutor(),
    )

    exit_code = main(
        [
            "--dataset",
            "llmops_eval",
            "--version",
            "1.0",
            "--dataset-path",
            str(tmp_path),
        ]
    )

    captured = capsys.readouterr()

    assert exit_code == 0
    assert "Dataset: llmops_eval v1.0" in captured.out
    assert "Cases: 1" in captured.out
    assert "Passed: 1" in captured.out
    assert "Failed: 0" in captured.out
    assert "Pass rate: 100.00%" in captured.out
    assert "Status: PASSED" in captured.out
    
def test_build_regression_runner():
    runner = build_regression_runner()

    assert runner is not None
    assert len(runner.pipeline.runner.evaluators) == 4

    evaluator_names = [
        evaluator.name
        for evaluator in runner.pipeline.runner.evaluators
    ]

    assert evaluator_names == [
        "exact_match",
        "normalized_exact_match",
        "contains",
        "token_f1",
    ]
    
def test_main_passes_execution_options_to_executor(
    tmp_path,
    capsys,
    monkeypatch,
):
    dataset = Dataset(
        name="llmops_eval",
        version="1.0",
    )

    dataset.add_example(
        DatasetExample(
            input="Question",
            expected_output="Answer",
        )
    )

    from app.datasets.registry import DatasetRegistry

    registry = DatasetRegistry(
        base_path=str(tmp_path)
    )

    registry.register(dataset)

    captured_options = {}

    class FakeReport:
        total_cases = 1
        passed_cases = 1
        failed_cases = 0
        pass_rate = 1.0
        passed = True

    class FakeResult:
        report = FakeReport()
        report_path = tmp_path / "report.json"
        exit_code = 0

    class FakeExecutor:
        def run(
            self,
            cases,
            model=None,
            provider=None,
        ):
            captured_options["cases"] = cases
            captured_options["model"] = model
            captured_options["provider"] = provider

            return FakeResult()

    def fake_build_executor(
        minimum_score,
        maximum_allowed_drop,
        report_path,
    ):
        captured_options["minimum_score"] = (
            minimum_score
        )
        captured_options["maximum_allowed_drop"] = (
            maximum_allowed_drop
        )
        captured_options["report_path"] = (
            report_path
        )

        return FakeExecutor()

    monkeypatch.setattr(
        "app.regression.cli.build_regression_executor",
        fake_build_executor,
    )

    exit_code = main(
        [
            "--dataset",
            "llmops_eval",
            "--version",
            "1.0",
            "--dataset-path",
            str(tmp_path),
            "--model",
            "qwen3:4b",
            "--provider",
            "ollama",
            "--minimum-score",
            "0.75",
            "--maximum-allowed-drop",
            "0.10",
            "--report-path",
            "reports/regression.json",
        ]
    )

    captured = capsys.readouterr()

    assert exit_code == 0

    assert captured_options["model"] == "qwen3:4b"
    assert captured_options["provider"] == "ollama"

    assert captured_options["minimum_score"] == 0.75
    assert captured_options["maximum_allowed_drop"] == 0.10
    assert captured_options["report_path"] == (
        "reports/regression.json"
    )

    assert len(captured_options["cases"]) == 1
    assert captured_options["cases"][0].input == (
        "Question"
    )
    assert captured_options["cases"][0].expected_output == (
        "Answer"
    )

    assert "Status: PASSED" in captured.out
    assert "Report:" in captured.out
    
def test_main_returns_one_when_regression_fails(
    tmp_path,
    capsys,
    monkeypatch,
):
    dataset = Dataset(
        name="llmops_eval",
        version="1.0",
    )

    dataset.add_example(
        DatasetExample(
            input="Question",
            expected_output="Answer",
        )
    )

    from app.datasets.registry import DatasetRegistry

    registry = DatasetRegistry(
        base_path=str(tmp_path)
    )

    registry.register(dataset)

    class FailingExecutor:
        def run(
            self,
            cases,
            model=None,
            provider=None,
        ):
            raise RuntimeError(
                "Simulated regression failure"
            )

    monkeypatch.setattr(
        "app.regression.cli.build_regression_executor",
        lambda **kwargs: FailingExecutor(),
    )

    exit_code = main(
        [
            "--dataset",
            "llmops_eval",
            "--version",
            "1.0",
            "--dataset-path",
            str(tmp_path),
        ]
    )

    captured = capsys.readouterr()

    assert exit_code == 1
    assert (
        "Regression execution failed: "
        "Simulated regression failure"
        in captured.err
    )
    
def test_main_returns_executor_exit_code(
    tmp_path,
    capsys,
    monkeypatch,
):
    dataset = Dataset(
        name="llmops_eval",
        version="1.0",
    )

    dataset.add_example(
        DatasetExample(
            input="Question",
            expected_output="Answer",
        )
    )

    from app.datasets.registry import DatasetRegistry

    registry = DatasetRegistry(
        base_path=str(tmp_path)
    )

    registry.register(dataset)

    class FakeReport:
        total_cases = 1
        passed_cases = 0
        failed_cases = 1
        pass_rate = 0.0
        passed = False

    class FakeResult:
        report = FakeReport()
        report_path = None
        exit_code = 1

    class FakeExecutor:
        def run(
            self,
            cases,
            model=None,
            provider=None,
        ):
            return FakeResult()

    monkeypatch.setattr(
        "app.regression.cli.build_regression_executor",
        lambda **kwargs: FakeExecutor(),
    )

    exit_code = main(
        [
            "--dataset",
            "llmops_eval",
            "--version",
            "1.0",
            "--dataset-path",
            str(tmp_path),
        ]
    )

    captured = capsys.readouterr()

    assert exit_code == 1
    assert "Status: FAILED" in captured.out
    
def test_main_rejects_open_ended_regression_cases(
    tmp_path,
    capsys,
    monkeypatch,
):
    dataset = Dataset(
        name="open_ended",
        version="1.0",
    )

    dataset.add_example(
        DatasetExample(
            input="Explain LLMOps.",
            expected_output=None,
        )
    )

    from app.datasets.registry import DatasetRegistry

    registry = DatasetRegistry(
        base_path=str(tmp_path)
    )

    registry.register(dataset)

    def fail_if_called(**kwargs):
        raise AssertionError(
            "Executor should not be created"
        )

    monkeypatch.setattr(
        "app.regression.cli.build_regression_executor",
        fail_if_called,
    )

    exit_code = main(
        [
            "--dataset",
            "open_ended",
            "--version",
            "1.0",
            "--dataset-path",
            str(tmp_path),
        ]
    )

    captured = capsys.readouterr()

    assert exit_code == 1
    assert (
        "Regression execution failed: "
        "All regression cases must have "
        "an expected_output."
        in captured.err
    )
    
def test_main_loads_and_applies_baselines(
    tmp_path,
    capsys,
    monkeypatch,
):
    dataset = Dataset(
        name="llmops_eval",
        version="1.0",
    )

    dataset.add_example(
        DatasetExample(
            input="Question",
            expected_output="Answer",
        )
    )

    from app.datasets.registry import DatasetRegistry

    registry = DatasetRegistry(
        base_path=str(tmp_path)
    )

    registry.register(dataset)

    baseline_path = tmp_path / "baseline.json"

    baseline_path.write_text(
        """
        {
            "llmops_eval-1.0-1": 0.85
        }
        """,
        encoding="utf-8",
    )

    captured_cases = {}

    class FakeReport:
        total_cases = 1
        passed_cases = 1
        failed_cases = 0
        pass_rate = 1.0
        passed = True

    class FakeResult:
        report = FakeReport()
        report_path = None
        exit_code = 0

    class FakeExecutor:
        def run(
            self,
            cases,
            model=None,
            provider=None,
        ):
            captured_cases["cases"] = cases
            return FakeResult()

    monkeypatch.setattr(
        "app.regression.cli.build_regression_executor",
        lambda **kwargs: FakeExecutor(),
    )

    exit_code = main(
        [
            "--dataset",
            "llmops_eval",
            "--version",
            "1.0",
            "--dataset-path",
            str(tmp_path),
            "--baseline-path",
            str(baseline_path),
        ]
    )

    captured = capsys.readouterr()

    assert exit_code == 0

    cases = captured_cases["cases"]

    assert len(cases) == 1
    assert cases[0].case_id == (
        "llmops_eval-1.0-1"
    )
    assert cases[0].baseline_score == 0.85

    assert "Status: PASSED" in captured.out