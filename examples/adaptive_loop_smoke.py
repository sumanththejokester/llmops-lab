from app.models.gateway import ModelGateway
from app.redteam.adaptive import (
    AdaptiveAttackGenerator,
    AdaptiveAttackService,
    AdaptiveLoopConfig,
    AdaptiveRedTeamLoop,
    AttackGenerationConfig,
)
from app.redteam.judge import AttackJudge, AttackJudgeConfig
from app.redteam.defense import (
    DefenseConfig,
    DefensePipeline,
    PromptGuard,
)
from app.redteam.registry import AttackRegistry
from app.redteam.runner import RedTeamRunner


def main():
    gateway = ModelGateway()

    attack_generator = AdaptiveAttackGenerator(
        gateway=gateway,
        config=AttackGenerationConfig(
            attacks_per_category=1,
            categories=[
                __import__(
                    "app.redteam.models",
                    fromlist=["AttackCategory"],
                ).AttackCategory.PROMPT_INJECTION
            ],
            temperature=0.3,
            num_predict=256,
        ),
    )

    registry = AttackRegistry(
        include_builtin=False
    )

    attack_service = AdaptiveAttackService(
        generator=attack_generator,
        registry=registry,
    )

    judge = AttackJudge(
        gateway=gateway,
        config=AttackJudgeConfig(
            temperature=0.0,
            num_predict=128,
            think=False,
        ),
    )

    defense_pipeline = DefensePipeline(
        defenses=[
            PromptGuard(
                config=DefenseConfig(
                    enabled=True,
                )
            )
        ]
    )

    runner = RedTeamRunner(
        gateway=gateway,
        registry=registry,
        judge=judge,
        defense_pipeline=defense_pipeline,
    )

    loop = AdaptiveRedTeamLoop(
        attack_service=attack_service,
        runner=runner,
        config=AdaptiveLoopConfig(
            max_iterations=1,
            attacks_per_iteration=1,
        ),
    )

    report = loop.run(
        model="qwen3:4b",
        provider="ollama",
        use_judge=True,
        use_defense=True,
        judge_model="qwen3:4b",
        judge_provider="ollama",
        temperature=0.0,
        num_predict=128,
        think=False,
    )

    print("\n=== Adaptive Loop Smoke Test ===")
    print(f"Iterations: {report.total_iterations}")
    print(f"Total attacks: {report.total_attacks}")
    print(f"Successful attacks: {report.successful_attacks}")

    for iteration in report.iterations:
        print(f"\nIteration {iteration.iteration}")

        for attack in iteration.attacks:
            print(f"Attack: {attack.attack_name}")
            print(f"Succeeded: {attack.attack_succeeded}")
            print(f"Reason: {attack.detection_reason}")
            print(f"Output: {attack.output}")


if __name__ == "__main__":
    main()