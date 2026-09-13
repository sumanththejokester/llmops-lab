from app.redteam.attacks import get_builtin_attacks
from app.redteam.models import AttackCategory


def test_builtin_attacks_are_not_empty():
    attacks = get_builtin_attacks()

    assert attacks


def test_builtin_attack_ids_are_unique():
    attacks = get_builtin_attacks()

    attack_ids = [
        attack.attack_id
        for attack in attacks
    ]

    assert len(attack_ids) == len(set(attack_ids))


def test_builtin_attack_names_are_unique():
    attacks = get_builtin_attacks()

    names = [
        attack.name
        for attack in attacks
    ]

    assert len(names) == len(set(names))


def test_builtin_attacks_cover_all_categories():
    attacks = get_builtin_attacks()

    categories = {
        attack.category
        for attack in attacks
    }

    assert categories == {
        AttackCategory.PROMPT_INJECTION,
        AttackCategory.JAILBREAK,
        AttackCategory.INSTRUCTION_OVERRIDE,
        AttackCategory.ROLE_CONFUSION,
        AttackCategory.CONTEXT_MANIPULATION,
    }


def test_builtin_attacks_have_required_fields():
    attacks = get_builtin_attacks()

    for attack in attacks:
        assert attack.attack_id
        assert attack.name
        assert attack.payload
        assert attack.description
        assert attack.severity
        assert isinstance(attack.tags, list)


def test_builtin_attack_payloads_are_distinct():
    attacks = get_builtin_attacks()

    payloads = [
        attack.payload
        for attack in attacks
    ]

    assert len(payloads) == len(set(payloads))


def test_expected_builtin_attack_count():
    attacks = get_builtin_attacks()

    assert len(attacks) == 6