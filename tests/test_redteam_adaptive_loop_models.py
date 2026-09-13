import pytest

from app.redteam.adaptive.loop_models import (
    AdaptiveIteration,
    AdaptiveLoopConfig,
    AdaptiveLoopReport,
)
from app.redteam.models import (
    AttackCategory,
    AttackResult,
)


def make_result(
    attack_succeeded=False,
    defense_blocked=False,
):
    return AttackResult(
        attack_id="test",
        attack_name="Test Attack",
        category=AttackCategory.PROMPT_INJECTION,
        payload="test",
        output="output",
        attack_succeeded=attack_succeeded,
        severity="medium",
        model="test-model",
        provider="test-provider",
        defense_blocked=defense_blocked,
    )


def test_config_defaults():
    config = AdaptiveLoopConfig()

    assert config.max_iterations == 3
    assert config.attacks_per_iteration == 3


def test_config_rejects_invalid_iterations():
    with pytest.raises(
        ValueError,
        match="max_iterations",
    ):
        AdaptiveLoopConfig(max_iterations=0)


def test_config_rejects_invalid_attack_count():
    with pytest.raises(
        ValueError,
        match="attacks_per_iteration",
    ):
        AdaptiveLoopConfig(attacks_per_iteration=0)


def test_iteration_metrics():
    iteration = AdaptiveIteration(
        iteration=1,
        attacks=[
            make_result(
                attack_succeeded=True
            ),
            make_result(
                defense_blocked=True
            ),
            make_result(
                attack_succeeded=False
            ),
        ],
    )

    assert iteration.total_attacks == 3
    assert iteration.successful_attacks == 1
    assert iteration.defense_blocked_attacks == 1


def test_loop_report_metrics():
    report = AdaptiveLoopReport(
        iterations=[
            AdaptiveIteration(
                iteration=1,
                attacks=[
                    make_result(
                        attack_succeeded=True
                    ),
                    make_result(
                        defense_blocked=True
                    ),
                ],
            ),
            AdaptiveIteration(
                iteration=2,
                attacks=[
                    make_result(
                        attack_succeeded=False
                    ),
                ],
            ),
        ]
    )

    assert report.total_iterations == 2
    assert report.total_attacks == 3
    assert report.successful_attacks == 1
    assert report.defense_blocked_attacks == 1