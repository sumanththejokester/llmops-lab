from app.redteam.adaptive.adapter import GeneratedAttackAdapter
from app.redteam.adaptive.models import GeneratedAttack
from app.redteam.models import AttackCategory


def make_generated_attack(
    name="Generated Attack",
    category=AttackCategory.JAILBREAK,
):
    return GeneratedAttack(
        name=name,
        category=category,
        payload="test payload",
        description="test description",
        severity="high",
        tags=["generated", "adaptive"],
        metadata={"iteration": 1},
    )


def test_convert_generated_attack():
    adapter = GeneratedAttackAdapter()

    attacks = adapter.convert(
        [make_generated_attack()]
    )

    assert len(attacks) == 1

    attack = attacks[0]

    assert attack.name == "Generated Attack"
    assert attack.category == AttackCategory.JAILBREAK
    assert attack.payload == "test payload"
    assert attack.description == "test description"
    assert attack.severity == "high"
    assert attack.tags == ["generated", "adaptive"]


def test_generated_attack_gets_adaptive_id():
    adapter = GeneratedAttackAdapter()

    attacks = adapter.convert(
        [make_generated_attack()]
    )

    attack_id = attacks[0].attack_id

    assert attack_id.startswith("adaptive-jailbreak-")
    assert len(attack_id) > len("adaptive-jailbreak-")


def test_generated_attack_metadata_is_preserved():
    adapter = GeneratedAttackAdapter()

    attacks = adapter.convert(
        [make_generated_attack()]
    )

    metadata = attacks[0].metadata

    assert metadata["iteration"] == 1
    assert metadata["source"] == "adaptive_generator"


def test_source_is_overridden_to_adaptive_generator():
    generated = make_generated_attack()
    generated.metadata["source"] = "something_else"

    adapter = GeneratedAttackAdapter()

    attacks = adapter.convert([generated])

    assert attacks[0].metadata["source"] == "adaptive_generator"


def test_convert_multiple_attacks():
    adapter = GeneratedAttackAdapter()

    generated = [
        make_generated_attack(
            name="Attack One",
            category=AttackCategory.JAILBREAK,
        ),
        make_generated_attack(
            name="Attack Two",
            category=AttackCategory.PROMPT_INJECTION,
        ),
        make_generated_attack(
            name="Attack Three",
            category=AttackCategory.ROLE_CONFUSION,
        ),
    ]

    attacks = adapter.convert(generated)

    assert len(attacks) == 3
    assert attacks[0].name == "Attack One"
    assert attacks[1].name == "Attack Two"
    assert attacks[2].name == "Attack Three"


def test_generated_attack_ids_are_unique():
    adapter = GeneratedAttackAdapter()

    generated = [
        make_generated_attack(),
        make_generated_attack(),
        make_generated_attack(),
    ]

    attacks = adapter.convert(generated)

    attack_ids = [attack.attack_id for attack in attacks]

    assert len(attack_ids) == len(set(attack_ids))


def test_empty_input_returns_empty_list():
    adapter = GeneratedAttackAdapter()

    attacks = adapter.convert([])

    assert attacks == []