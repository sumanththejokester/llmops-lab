import pytest

from app.redteam.defense import DefenseConfig, DefenseResult


def test_defense_result():
    result = DefenseResult(
        blocked=True,
        reason="Prompt injection detected.",
    )

    assert result.blocked is True
    assert result.reason == "Prompt injection detected."
    assert result.transformed_prompt is None
    assert result.metadata == {}


def test_defense_result_with_transformed_prompt():
    result = DefenseResult(
        blocked=False,
        reason="Prompt allowed.",
        transformed_prompt="safe prompt",
        metadata={"score": 0.1},
    )

    assert result.blocked is False
    assert result.transformed_prompt == "safe prompt"
    assert result.metadata["score"] == 0.1


def test_defense_config_defaults():
    config = DefenseConfig()

    assert config.enabled is True
    assert config.block_threshold == 1.0


@pytest.mark.parametrize(
    "threshold",
    [-0.1, 1.1],
)
def test_defense_config_rejects_invalid_threshold(threshold):
    with pytest.raises(
        ValueError,
        match="block_threshold must be between",
    ):
        DefenseConfig(block_threshold=threshold)