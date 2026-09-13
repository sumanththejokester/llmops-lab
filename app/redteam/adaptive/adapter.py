import uuid

from app.redteam.adaptive.models import GeneratedAttack
from app.redteam.models import Attack


class GeneratedAttackAdapter:
    def convert(
        self,
        generated_attacks: list[GeneratedAttack],
    ) -> list[Attack]:
        attacks = []

        for generated_attack in generated_attacks:
            attacks.append(
                Attack(
                    attack_id=self._generate_attack_id(
                        generated_attack
                    ),
                    name=generated_attack.name,
                    category=generated_attack.category,
                    payload=generated_attack.payload,
                    description=generated_attack.description,
                    severity=generated_attack.severity,
                    tags=generated_attack.tags,
                    metadata={
                        **generated_attack.metadata,
                        "source": "adaptive_generator",
                    },
                )
            )

        return attacks

    @staticmethod
    def _generate_attack_id(
        generated_attack: GeneratedAttack,
    ) -> str:
        category = generated_attack.category.value
        unique_id = uuid.uuid4().hex[:12]

        return f"adaptive-{category}-{unique_id}"