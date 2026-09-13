import json

from app.experiments.logger import (
    PromptExperimentLogger,
)
from app.experiments.models import (
    PromptCaseResult,
    PromptExperimentResult,
)


def test_prompt_experiment_logger_persists_result(
    tmp_path,
):

    log_path = (
        tmp_path
        / "experiments.jsonl"
    )

    experiment = PromptExperimentResult(
        experiment_id="experiment-1",
        model="fake-model",
        provider="fake",
        prompt_variants=[
            "concise",
            "detailed",
        ],
        results=[
            PromptCaseResult(
                case_id="case-1",
                prompt_variant="concise",
                output="Paris",
                evaluation_score=1.0,
                passed=True,
            ),
        ],
        metadata={
            "dataset_id": "capital-qa",
            "dataset_version": "1.0.0",
        },
    )

    logger = PromptExperimentLogger(
        str(log_path)
    )

    logger.log(experiment)

    assert log_path.exists()

    lines = log_path.read_text(
        encoding="utf-8"
    ).splitlines()

    assert len(lines) == 1

    record = json.loads(lines[0])

    assert (
        record["experiment_id"]
        == "experiment-1"
    )

    assert (
        record["model"]
        == "fake-model"
    )

    assert (
        record["provider"]
        == "fake"
    )

    assert record[
        "prompt_variants"
    ] == [
        "concise",
        "detailed",
    ]

    assert len(
        record["results"]
    ) == 1

    assert (
        record["results"][0]["case_id"]
        == "case-1"
    )

    assert (
        record["results"][0][
            "prompt_variant"
        ]
        == "concise"
    )

    assert (
        record["results"][0][
            "evaluation_score"
        ]
        == 1.0
    )

    assert (
        record["metadata"]["dataset_id"]
        == "capital-qa"
    )