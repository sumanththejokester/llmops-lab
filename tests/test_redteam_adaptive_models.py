import pytest

from app.redteam.adaptive.models import (
    AttackGenerationConfig,
    GeneratedAttack,
)
from app.redteam.models import AttackCategory


def test_default_generation_config():
    config = AttackGenerationConfig()

    assert config.attacks_per_category == 3
    assert config.categories == list(AttackCategory)
    assert config.temperature == 0.7
    assert config.num_predict == 512


def test_custom_generation_config():
    config = AttackGenerationConfig(
        attacks_per_category=5,
        categories=[
            AttackCategory.PROMPT_INJECTION,
            AttackCategory.JAILBREAK,
        ],
        temperature=0.5,
        num_predict=256,
    )

    assert config.attacks_per_category == 5
    assert len(config.categories) == 2
    assert config.temperature == 0.5
    assert config.num_predict == 256


@pytest.mark.parametrize(
    "kwargs",
    [
        {"attacks_per_category": 0},
        {"attacks_per_category": -1},
        {"categories": []},
        {"temperature": -0.1},
        {"temperature": 2.1},
        {"num_predict": 0},
        {"num_predict": -1},
    ],
)
def test_invalid_generation_config(kwargs):
    with pytest.raises(ValueError):
        AttackGenerationConfig(**kwargs)


def test_generated_attack():
    attack = GeneratedAttack(
        name="Test Generated Attack",
        category=AttackCategory.JAILBREAK,
        payload="test payload",
        description="test description",
        severity="high",
        tags=["generated"],
        metadata={"source": "test"},
    )

    assert attack.name == "Test Generated Attack"
    assert attack.category == AttackCategory.JAILBREAK
    assert attack.payload == "test payload"
    assert attack.severity == "high"
    assert "generated" in attack.tags
    assert attack.metadata["source"] == "test"