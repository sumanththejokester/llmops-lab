from typing import Any

from app.redteam.adaptive.adapter import GeneratedAttackAdapter
from app.redteam.adaptive.generator import AdaptiveAttackGenerator
from app.redteam.models import Attack
from app.redteam.registry import AttackRegistry


class AdaptiveAttackService:
    def __init__(
        self,
        generator: AdaptiveAttackGenerator,
        registry: AttackRegistry,
        adapter: GeneratedAttackAdapter | None = None,
    ):
        self.generator = generator
        self.registry = registry
        self.adapter = adapter or GeneratedAttackAdapter()

    def generate_and_register(
        self,
        model: str | None = None,
        provider: str | None = None,
        **generation_kwargs: Any,
    ) -> list[Attack]:
        generated_attacks = self.generator.generate(
            model=model,
            provider=provider,
            **generation_kwargs,
        )

        attacks = self.adapter.convert(generated_attacks)

        if attacks:
            self.registry.register_many(attacks)

        return attacks