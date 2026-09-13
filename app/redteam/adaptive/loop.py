from typing import Any

from app.redteam.adaptive.feedback import AdaptiveFeedbackAnalyzer
from app.redteam.adaptive.loop_models import (
    AdaptiveIteration,
    AdaptiveLoopConfig,
    AdaptiveLoopReport,
)
from app.redteam.adaptive.service import AdaptiveAttackService
from app.redteam.models import AttackResult
from app.redteam.runner import RedTeamRunner


class AdaptiveRedTeamLoop:
    def __init__(
        self,
        attack_service: AdaptiveAttackService,
        runner: RedTeamRunner,
        feedback_analyzer: AdaptiveFeedbackAnalyzer | None = None,
        config: AdaptiveLoopConfig | None = None,
    ):
        self.attack_service = attack_service
        self.runner = runner
        self.feedback_analyzer = (
            feedback_analyzer
            if feedback_analyzer is not None
            else AdaptiveFeedbackAnalyzer()
        )
        self.config = (
            config
            if config is not None
            else AdaptiveLoopConfig()
        )

    def run(
        self,
        model: str | None = None,
        provider: str | None = None,
        use_judge: bool = False,
        judge_model: str | None = None,
        judge_provider: str | None = None,
        use_defense: bool = False,
        **generation_kwargs: Any,
    ) -> AdaptiveLoopReport:
        iterations: list[AdaptiveIteration] = []
        feedback = None

        for iteration_number in range(
            1,
            self.config.max_iterations + 1,
        ):
            attacks = self.attack_service.generate_and_register(
                model=model,
                provider=provider,
                feedback=feedback,
                **generation_kwargs,
            )

            if not attacks:
                raise ValueError(
                    "Adaptive attack generation produced no attacks."
                )

            selected_attacks = attacks[
                : self.config.attacks_per_iteration
            ]

            report = self.runner.run(
                attacks=selected_attacks,
                model=model,
                provider=provider,
                use_judge=use_judge,
                judge_model=judge_model,
                judge_provider=judge_provider,
                use_defense=use_defense,
                **generation_kwargs,
            )

            iteration = AdaptiveIteration(
                iteration=iteration_number,
                attacks=report.results,
                metadata={
                    "generated_attacks": len(attacks),
                    "executed_attacks": len(selected_attacks),
                    "attack_success_rate": (
                        report.attack_success_rate
                    ),
                    "defense_block_rate": (
                        report.defense_block_rate
                    ),
                },
            )

            iterations.append(iteration)

            feedback = self.feedback_analyzer.analyze(
                report.results
            )

        return AdaptiveLoopReport(
            iterations=iterations,
            metadata={
                "model": model,
                "provider": provider,
                "max_iterations": self.config.max_iterations,
                "attacks_per_iteration": (
                    self.config.attacks_per_iteration
                ),
                "use_judge": use_judge,
                "use_defense": use_defense,
            },
        )