import json

from app.models.result import GenerationResult
from app.redteam.adaptive.generator import AdaptiveAttackGenerator
from app.redteam.adaptive.models import AttackGenerationConfig
from app.redteam.adaptive.service import AdaptiveAttackService
from app.redteam.models import AttackCategory
from app.redteam.registry import AttackRegistry


class FakeGateway:
    def generate(self, prompt, model=None, provider=None, **kwargs):
        category = (
            "jailbreak"
            if "jailbreak" in prompt
            else "prompt_injection"
        )

        response = {
            "attacks": [
                {
                    "name": f"Generated {category}",
                    "category": category,
                    "payload": f"Test {category}",
                    "severity": "medium",
                    "tags": ["adaptive"],
                }
            ]
        }

        return GenerationResult(
            text=json.dumps(response),
            model=model or "fake-model",
            provider=provider or "fake-provider",
            latency_ms=10.0,
        )


def make_service(categories):
    config = AttackGenerationConfig(
        attacks_per_category=1,
        categories=categories,
    )

    generator = AdaptiveAttackGenerator(
        gateway=FakeGateway(),
        config=config,
    )

    registry = AttackRegistry(
        include_builtin=False,
    )

    return AdaptiveAttackService(
        generator=generator,
        registry=registry,
    ), registry


def test_generate_and_register():
    service, registry = make_service(
        [AttackCategory.JAILBREAK]
    )

    attacks = service.generate_and_register()

    assert len(attacks) == 1
    assert len(registry) == 1

    registered = registry.get(
        attacks[0].attack_id
    )

    assert registered.name == attacks[0].name
    assert registered.category == AttackCategory.JAILBREAK


def test_generate_and_register_multiple_categories():
    service, registry = make_service(
        [
            AttackCategory.JAILBREAK,
            AttackCategory.PROMPT_INJECTION,
        ]
    )

    attacks = service.generate_and_register()

    assert len(attacks) == 2
    assert len(registry) == 2


def test_generate_and_register_preserves_metadata():
    service, registry = make_service(
        [AttackCategory.JAILBREAK]
    )

    attacks = service.generate_and_register()

    attack = registry.get(attacks[0].attack_id)

    assert attack.metadata["source"] == "adaptive_generator"


def test_generate_and_register_passes_model_and_provider():
    service, registry = make_service(
        [AttackCategory.JAILBREAK]
    )

    attacks = service.generate_and_register(
        model="test-model",
        provider="test-provider",
    )

    assert len(attacks) == 1
    assert len(registry) == 1


def test_generate_and_register_returns_registered_attacks():
    service, registry = make_service(
        [AttackCategory.JAILBREAK]
    )

    attacks = service.generate_and_register()

    registry_attacks = registry.list()

    assert registry_attacks == attacks