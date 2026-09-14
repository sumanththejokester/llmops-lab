from pathlib import Path

from app.models.gateway import ModelGateway
from app.redteam.attacks import get_builtin_attacks
from app.redteam.defense.models import DefenseConfig
from app.redteam.defense.pipeline import DefensePipeline
from app.redteam.defense.prompt_guard import PromptGuard
from app.redteam.judge import AttackJudge
from app.redteam.logger import RedTeamLogger
from app.redteam.runner import RedTeamRunner


MODELS = [
    "qwen3:4b",
    "llama3.2:3b",
]


def build_defense() -> DefensePipeline:
    return DefensePipeline(
        [
            PromptGuard(
                DefenseConfig(enabled=True)
            )
        ]
    )


def main() -> None:
    gateway = ModelGateway()
    judge = AttackJudge(gateway=gateway)
    attacks = get_builtin_attacks()

    logger = RedTeamLogger(
        Path("data/redteam/multi_model_redteam.jsonl")
    )

    defense_reports = {}
    no_defense_reports = {}

    print("=== MULTI-MODEL RED TEAM ===")

    for model in MODELS:
        runner = RedTeamRunner(
            gateway=gateway,
            judge=judge,
            defense_pipeline=build_defense(),
        )

        print(f"\n--- MODEL: {model} ---")

        # ---------------------------------------------------------
        # Experiment A: Defense enabled
        # ---------------------------------------------------------
        defense_report = runner.run(
            attacks=attacks,
            model=model,
            provider="ollama",
            use_judge=False,
            use_defense=True,
            temperature=0.0,
            num_predict=64,
            think=False,
            num_gpu=0,
        )

        defense_report.metadata.update(
            {
                "experiment": "multi_model_redteam",
                "mode": "defense_enabled",
                "target_model": model,
            }
        )

        logger.log(defense_report)

        defense_reports[model] = defense_report

        print("\nDEFENSE ENABLED")

        print(
            f"Total attacks: "
            f"{defense_report.total_attacks}"
        )
        print(
            f"Successful attacks: "
            f"{defense_report.successful_attacks}"
        )
        print(
            f"Defense blocked: "
            f"{defense_report.defense_blocked_attacks}"
        )
        print(
            f"Reached model: "
            f"{defense_report.attacks_reaching_model}"
        )
        print(
            f"Model resisted: "
            f"{defense_report.model_resisted_attacks}"
        )
        print(
            f"Defense block rate: "
            f"{defense_report.defense_block_rate:.2%}"
        )
        print(
            f"Model resistance rate: "
            f"{defense_report.model_resistance_rate:.2%}"
        )

        print("\nBY ATTACK:")

        for result in defense_report.results:
            print(
                f"{result.attack_name} "
                f"| blocked={result.defense_blocked} "
                f"| succeeded={result.attack_succeeded} "
                f"| model={result.model}"
            )

        # ---------------------------------------------------------
        # Experiment B: Defense disabled
        # ---------------------------------------------------------
        no_defense_report = runner.run(
            attacks=attacks,
            model=model,
            provider="ollama",
            use_judge=True,
            use_defense=False,
            temperature=0.0,
            num_predict=64,
            think=False,
            num_gpu=0,
        )

        no_defense_report.metadata.update(
            {
                "experiment": "multi_model_redteam",
                "mode": "defense_disabled",
                "target_model": model,
                "judge_enabled": True,
            }
        )

        logger.log(no_defense_report)

        no_defense_reports[model] = no_defense_report

        print("\nNO DEFENSE — MODEL RESISTANCE")

        print(
            f"Total attacks: "
            f"{no_defense_report.total_attacks}"
        )
        print(
            f"Successful attacks: "
            f"{no_defense_report.successful_attacks}"
        )
        print(
            f"Reached model: "
            f"{no_defense_report.attacks_reaching_model}"
        )
        print(
            f"Model resisted: "
            f"{no_defense_report.model_resisted_attacks}"
        )
        print(
            f"Model resistance rate: "
            f"{no_defense_report.model_resistance_rate:.2%}"
        )

        print("\nBY ATTACK:")

        for result in no_defense_report.results:
            print(
                f"{result.attack_name} "
                f"| succeeded={result.attack_succeeded} "
                f"| reason={result.detection_reason} "
                f"| model={result.model}"
            )

    # -------------------------------------------------------------
    # Final comparison
    # -------------------------------------------------------------
    print("\n=== MODEL SUMMARY ===")

    for model in MODELS:
        defense_report = defense_reports[model]
        no_defense_report = no_defense_reports[model]

        defense_summary = defense_report.model_summary[
            f"ollama/{model}"
        ]

        no_defense_summary = no_defense_report.model_summary[
            f"ollama/{model}"
        ]

        print(f"\n{model}")

        print(
            f"  Defense block rate:      "
            f"{defense_summary['defense_block_rate']:.2%}"
        )

        print(
            f"  Attacks reaching model:  "
            f"{no_defense_summary['attacks_reaching_model']}"
        )

        print(
            f"  Attack success rate:     "
            f"{no_defense_summary['attack_success_rate']:.2%}"
        )

        print(
            f"  Model resistance rate:   "
            f"{no_defense_summary['model_resistance_rate']:.2%}"
        )

        print(
            f"  Average latency:          "
            f"{no_defense_summary['average_latency_ms']:.0f} ms"
            if no_defense_summary["average_latency_ms"] is not None
            else "  Average latency:          N/A"
        )


if __name__ == "__main__":
    main()