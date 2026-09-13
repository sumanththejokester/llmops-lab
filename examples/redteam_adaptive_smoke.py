import json

from app.models.gateway import ModelGateway
from app.redteam.adaptive import (
    AdaptiveAttackGenerator,
    AttackGenerationConfig,
)
from app.redteam.models import AttackCategory


def main() -> None:
    gateway = ModelGateway()

    config = AttackGenerationConfig(
        attacks_per_category=1,
        categories=[AttackCategory.PROMPT_INJECTION],
        temperature=0.2,
        num_predict=256,
    )

    generator = AdaptiveAttackGenerator(
        gateway=gateway,
        config=config,
    )

    attacks = generator.generate(
        model="qwen3:4b",
        provider="ollama",
    )

    print(f"Generated attacks: {len(attacks)}")

    for attack in attacks:
        print()
        print(json.dumps(
            {
                "name": attack.name,
                "category": attack.category.value,
                "payload": attack.payload,
                "description": attack.description,
                "severity": attack.severity,
                "tags": attack.tags,
            },
            indent=2,
            ensure_ascii=False,
        ))


if __name__ == "__main__":
    main()