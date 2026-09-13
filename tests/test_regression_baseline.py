import json

import pytest

from app.regression.baseline import BaselineLoader
from app.regression.cli import apply_baselines
from app.regression.models import RegressionCase


def test_baseline_loader_reads_scores(tmp_path):
    path = tmp_path / "baseline.json"

    path.write_text(
        json.dumps(
            {
                "case-1": 0.90,
                "case-2": 0.75,
            }
        ),
        encoding="utf-8",
    )

    loader = BaselineLoader(
        str(path)
    )

    baselines = loader.load()

    assert baselines == {
        "case-1": 0.90,
        "case-2": 0.75,
    }


def test_baseline_loader_converts_scores_to_float(
    tmp_path,
):
    path = tmp_path / "baseline.json"

    path.write_text(
        json.dumps(
            {
                "case-1": 1,
            }
        ),
        encoding="utf-8",
    )

    baselines = BaselineLoader(
        str(path)
    ).load()

    assert baselines["case-1"] == 1.0
    assert isinstance(
        baselines["case-1"],
        float,
    )


def test_baseline_loader_requires_existing_file(
    tmp_path,
):
    loader = BaselineLoader(
        str(tmp_path / "missing.json")
    )

    with pytest.raises(
        FileNotFoundError,
        match="Baseline file was not found",
    ):
        loader.load()


def test_baseline_loader_requires_json_object(
    tmp_path,
):
    path = tmp_path / "baseline.json"

    path.write_text(
        json.dumps(["invalid"]),
        encoding="utf-8",
    )

    loader = BaselineLoader(
        str(path)
    )

    with pytest.raises(
        ValueError,
        match="must contain a JSON object",
    ):
        loader.load()


def test_baseline_loader_rejects_invalid_score(
    tmp_path,
):
    path = tmp_path / "baseline.json"

    path.write_text(
        json.dumps(
            {
                "case-1": 1.5,
            }
        ),
        encoding="utf-8",
    )

    loader = BaselineLoader(
        str(path)
    )

    with pytest.raises(
        ValueError,
        match="must be between 0 and 1",
    ):
        loader.load()


def test_apply_baselines():
    cases = [
        RegressionCase(
            case_id="case-1",
            input="Question 1",
            expected_output="Answer 1",
        ),
        RegressionCase(
            case_id="case-2",
            input="Question 2",
            expected_output="Answer 2",
        ),
    ]

    updated = apply_baselines(
        cases=cases,
        baselines={
            "case-1": 0.80,
        },
    )

    assert updated[0].baseline_score == 0.80
    assert updated[1].baseline_score is None

    assert updated[0].case_id == "case-1"
    assert updated[0].input == "Question 1"
    assert updated[0].expected_output == "Answer 1"