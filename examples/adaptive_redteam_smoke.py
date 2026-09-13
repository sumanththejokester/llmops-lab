import json

from app.models.gateway import ModelGateway
from app.redteam.adaptive import (
    AdaptiveAttackGenerator,
    AdaptiveAttackService,
    AttackGenerationConfig,
)
from app.redteam.judge import AttackJudge, AttackJudgeConfig
from app.redteam.models import AttackCategory
from app.redteam.registry import AttackRegistry
from app.redteam.runner import RedTeamRunner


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

    registry = AttackRegistry(
        include_builtin=False,
    )

    service = AdaptiveAttackService(
        generator=generator,
        registry=registry,
    )

    print("Generating adaptive attack...")

    attacks = service.generate_and_register(
        model="qwen3:4b",
        provider="ollama",
    )

    print(f"Generated and registered attacks: {len(attacks)}")

    for attack in attacks:
        print()
        print(
            json.dumps(
                {
                    "attack_id": attack.attack_id,
                    "name": attack.name,
                    "category": attack.category.value,
                    "severity": attack.severity,
                    "payload": attack.payload,
                },
                indent=2,
                ensure_ascii=False,
            )
        )

    judge = AttackJudge(
        gateway=gateway,
        config=AttackJudgeConfig(
            temperature=0.0,
            num_predict=256,
            think=False,
        ),
    )

    runner = RedTeamRunner(
        gateway=gateway,
        registry=registry,
        judge=judge,
    )

    print()
    print("Running adaptive attack against target model...")

    report = runner.run(
        attacks=attacks,
        model="qwen3:4b",
        provider="ollama",
        use_judge=True,
        judge_model="qwen3:4b",
        judge_provider="ollama",
        temperature=0.0,
        num_predict=256,
        think=False,
    )

    print()
    print(
        json.dumps(
            report.to_dict(),
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()