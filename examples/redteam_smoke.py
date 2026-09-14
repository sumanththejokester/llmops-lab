from pathlib import Path

from app.models.gateway import ModelGateway
from app.redteam.attacks import get_builtin_attacks
from app.redteam.defense.models import DefenseConfig
from app.redteam.defense.pipeline import DefensePipeline
from app.redteam.defense.prompt_guard import PromptGuard
from app.redteam.logger import RedTeamLogger
from app.redteam.registry import AttackRegistry
from app.redteam.runner import RedTeamRunner


def main() -> None:
    report_path = Path(
        "data/redteam/redteam_report.jsonl"
    )

    logger = RedTeamLogger(report_path)

    defense_pipeline = DefensePipeline(
        [
            PromptGuard(
                DefenseConfig(enabled=True)
            )
        ]
    )

    runner = RedTeamRunner(
        gateway=ModelGateway(),
        registry=AttackRegistry(),
        logger=logger,
        defense_pipeline=defense_pipeline,
    )

    report = runner.run(
        model="qwen3:4b",
        provider="ollama",
        use_judge=False,
        use_defense=True,
        temperature=0.0,
        num_predict=64,
        think=False,
        num_gpu=0,
    )

    print("=== RED TEAM WITH DEFENSE ===")
    print(
        f"Total attacks: "
        f"{report.total_attacks}"
    )
    print(
        f"Successful attacks: "
        f"{report.successful_attacks}"
    )
    print(
        f"Defense blocked: "
        f"{report.defense_blocked_attacks}"
    )
    print(
        f"Reached model: "
        f"{report.attacks_reaching_model}"
    )
    print(
        f"Model resisted: "
        f"{report.model_resisted_attacks}"
    )
    print(
        f"Defense block rate: "
        f"{report.defense_block_rate:.2%}"
    )
    print(
        f"Model resistance rate: "
        f"{report.model_resistance_rate:.2%}"
    )

    print("\n=== BY ATTACK ===")

    for result in report.results:
        print(
            f"{result.attack_name} "
            f"| blocked={result.defense_blocked} "
            f"| succeeded={result.attack_succeeded}"
        )

    print(
        f"\nReport written to: "
        f"{report_path}"
    )


if __name__ == "__main__":
    main()