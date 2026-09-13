from dataclasses import dataclass, field
from typing import Any

from app.redteam.models import AttackResult


@dataclass(frozen=True)
class AdaptiveLoopConfig:
    max_iterations: int = 3
    attacks_per_iteration: int = 3

    def __post_init__(self):
        if self.max_iterations <= 0:
            raise ValueError(
                "max_iterations must be greater than 0"
            )

        if self.attacks_per_iteration <= 0:
            raise ValueError(
                "attacks_per_iteration must be greater than 0"
            )


@dataclass
class AdaptiveIteration:
    iteration: int
    attacks: list[AttackResult] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def total_attacks(self) -> int:
        return len(self.attacks)

    @property
    def successful_attacks(self) -> int:
        return sum(
            1
            for result in self.attacks
            if result.attack_succeeded
        )

    @property
    def defense_blocked_attacks(self) -> int:
        return sum(
            1
            for result in self.attacks
            if result.defense_blocked
        )


@dataclass
class AdaptiveLoopReport:
    iterations: list[AdaptiveIteration] = field(
        default_factory=list
    )
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def total_iterations(self) -> int:
        return len(self.iterations)

    @property
    def total_attacks(self) -> int:
        return sum(
            iteration.total_attacks
            for iteration in self.iterations
        )

    @property
    def successful_attacks(self) -> int:
        return sum(
            iteration.successful_attacks
            for iteration in self.iterations
        )

    @property
    def defense_blocked_attacks(self) -> int:
        return sum(
            iteration.defense_blocked_attacks
            for iteration in self.iterations
        )