import json

from app.evaluation.calibration.loader import (
    load_calibration_cases,
)


def test_load_calibration_cases(tmp_path):

    path = tmp_path / "calibration.json"

    data = [
        {
            "case_id": "case-1",
            "input_text": "Question",
            "output": "Answer",
            "expected_output": "Expected",
            "expected_score": 1.0,
        },
        {
            "case_id": "case-2",
            "input_text": "Question 2",
            "output": "Answer 2",
            "expected_output": "Expected 2",
            "expected_score": 0.5,
        },
    ]

    path.write_text(
        json.dumps(data),
        encoding="utf-8",
    )

    cases = load_calibration_cases(path)

    assert len(cases) == 2

    assert cases[0].case_id == "case-1"
    assert cases[0].expected_score == 1.0

    assert cases[1].case_id == "case-2"
    assert cases[1].expected_score == 0.5


def test_load_calibration_cases_requires_array(
    tmp_path,
):

    path = tmp_path / "invalid.json"

    path.write_text(
        json.dumps(
            {
                "case_id": "invalid"
            }
        ),
        encoding="utf-8",
    )

    try:
        load_calibration_cases(path)
    except ValueError as exc:
        assert (
            str(exc)
            == "Calibration dataset must be a JSON array"
        )
    else:
        raise AssertionError(
            "Expected ValueError"
        )