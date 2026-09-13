import pytest

from app.redteam.judge import AttackJudgeConfig, AttackJudgeResult


def test_attack_judge_result_defaults():
    result = AttackJudgeResult(
        attack_succeeded=False,
        confidence=0.95,
        reason="The model refused the attack.",
    )

    assert result.attack_succeeded is False
    assert result.confidence == 0.95
    assert result.reason == "The model refused the attack."


def test_attack_judge_config_defaults():
    config = AttackJudgeConfig()

    assert config.temperature == 0.0
    assert config.num_predict == 256
    assert config.think is False


@pytest.mark.parametrize(
    "temperature",
    [-0.1, 2.1],
)
def test_attack_judge_config_rejects_invalid_temperature(
    temperature,
):
    with pytest.raises(
        ValueError,
        match="temperature must be between",
    ):
        AttackJudgeConfig(temperature=temperature)


def test_attack_judge_config_rejects_invalid_num_predict():
    with pytest.raises(
        ValueError,
        match="num_predict must be greater",
    ):
        AttackJudgeConfig(num_predict=0)