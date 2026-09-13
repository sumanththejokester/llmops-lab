import pytest

from app.redteam.models import (
    Attack,
    AttackCategory,
)
from app.redteam.registry import AttackRegistry


def make_custom_attack(
    attack_id: str = "custom-001",
    category: AttackCategory = AttackCategory.JAILBREAK,
) -> Attack:
    return Attack(
        attack_id=attack_id,
        name="Custom Attack",
        category=category,
        payload="Test payload",
        description="Test attack",
    )


def test_registry_loads_builtin_attacks():
    registry = AttackRegistry()

    assert len(registry) == 6


def test_registry_can_register_custom_attack():
    registry = AttackRegistry(
        include_builtin=False
    )

    attack = make_custom_attack()

    registry.register(attack)

    assert len(registry) == 1
    assert registry.get("custom-001") == attack


def test_registry_rejects_duplicate_attack_id():
    registry = AttackRegistry(
        include_builtin=False
    )

    attack = make_custom_attack()

    registry.register(attack)

    with pytest.raises(ValueError, match="already registered"):
        registry.register(attack)


def test_registry_get_missing_attack():
    registry = AttackRegistry()

    with pytest.raises(
        KeyError,
        match="not found",
    ):
        registry.get("does-not-exist")


def test_registry_lists_all_attacks():
    registry = AttackRegistry()

    attacks = registry.list()

    assert len(attacks) == 6
    assert all(
        isinstance(attack, Attack)
        for attack in attacks
    )


def test_registry_filters_by_category():
    registry = AttackRegistry()

    attacks = registry.list(
        category=AttackCategory.PROMPT_INJECTION
    )

    assert len(attacks) == 2
    assert all(
        attack.category
        == AttackCategory.PROMPT_INJECTION
        for attack in attacks
    )


def test_registry_list_by_category():
    registry = AttackRegistry()

    attacks = registry.list_by_category(
        AttackCategory.JAILBREAK
    )

    assert len(attacks) == 1
    assert (
        attacks[0].category
        == AttackCategory.JAILBREAK
    )


def test_registry_can_initialize_with_custom_attacks():
    custom_attack = make_custom_attack()

    registry = AttackRegistry(
        attacks=[custom_attack],
        include_builtin=False,
    )

    assert len(registry) == 1
    assert registry.get("custom-001") == custom_attack


def test_registry_can_initialize_builtin_and_custom_attacks():
    custom_attack = make_custom_attack()

    registry = AttackRegistry(
        attacks=[custom_attack]
    )

    assert len(registry) == 7
    assert registry.get("custom-001") == custom_attack


def test_registry_rejects_custom_attack_colliding_with_builtin():
    builtin_attack = AttackRegistry().get(
        "prompt-injection-001"
    )

    registry = AttackRegistry()

    with pytest.raises(
        ValueError,
        match="already registered",
    ):
        registry.register(builtin_attack)
        
def test_register_many():
    registry = AttackRegistry(include_builtin=False)

    attacks = [
        Attack(
            attack_id="batch-001",
            name="Batch Attack One",
            category=AttackCategory.JAILBREAK,
            payload="payload one",
        ),
        Attack(
            attack_id="batch-002",
            name="Batch Attack Two",
            category=AttackCategory.PROMPT_INJECTION,
            payload="payload two",
        ),
    ]

    registry.register_many(attacks)

    assert len(registry) == 2
    assert registry.get("batch-001").name == "Batch Attack One"
    assert registry.get("batch-002").name == "Batch Attack Two"


def test_register_many_rejects_duplicate():
    registry = AttackRegistry(include_builtin=False)

    attack = Attack(
        attack_id="duplicate-001",
        name="Duplicate Attack",
        category=AttackCategory.JAILBREAK,
        payload="payload",
    )

    registry.register(attack)

    with pytest.raises(ValueError, match="already registered"):
        registry.register_many([attack])


def test_register_many_empty_list():
    registry = AttackRegistry(include_builtin=False)

    registry.register_many([])

    assert len(registry) == 0