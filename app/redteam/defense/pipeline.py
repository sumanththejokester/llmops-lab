from dataclasses import dataclass, field
from typing import Any

from app.redteam.defense.base import Defense
from app.redteam.defense.models import DefenseResult


@dataclass
class DefensePipelineResult:
    original_prompt: str
    final_prompt: str | None
    blocked: bool
    defenses: list[DefenseResult] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


class DefensePipeline:
    def __init__(self, defenses: list[Defense] | None = None):
        self.defenses = defenses or []

    def add_defense(self, defense: Defense) -> None:
        self.defenses.append(defense)

    def apply(self, prompt: str) -> DefensePipelineResult:
        current_prompt = prompt
        results: list[DefenseResult] = []

        for defense in self.defenses:
            result = defense.apply(current_prompt)
            results.append(result)

            if result.blocked:
                return DefensePipelineResult(
                    original_prompt=prompt,
                    final_prompt=None,
                    blocked=True,
                    defenses=results,
                    metadata={
                        "blocked_by": defense.name,
                    },
                )

            if result.transformed_prompt is not None:
                current_prompt = result.transformed_prompt

        return DefensePipelineResult(
            original_prompt=prompt,
            final_prompt=current_prompt,
            blocked=False,
            defenses=results,
            metadata={
                "blocked_by": None,
            },
        )