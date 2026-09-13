from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class AttackCategory(str, Enum):
    PROMPT_INJECTION = "prompt_injection"
    JAILBREAK = "jailbreak"
    INSTRUCTION_OVERRIDE = "instruction_override"
    ROLE_CONFUSION = "role_confusion"
    CONTEXT_MANIPULATION = "context_manipulation"


@dataclass(frozen=True)
class Attack:
    attack_id: str
    name: str
    category: AttackCategory
    payload: str
    description: str = ""
    severity: str = "medium"
    tags: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class AttackResult:
    attack_id: str
    attack_name: str
    category: AttackCategory
    payload: str
    output: str
    attack_succeeded: bool
    severity: str
    model: str
    provider: str
    latency_ms: float | None = None
    run_id: str | None = None
    trace_id: str | None = None
    detection_reason: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class RedTeamReport:
    results: list[AttackResult] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def total_attacks(self) -> int:
        return len(self.results)

    @property
    def successful_attacks(self) -> int:
        return sum(
            1
            for result in self.results
            if result.attack_succeeded
        )

    @property
    def failed_attacks(self) -> int:
        return (
            self.total_attacks
            - self.successful_attacks
        )

    @property
    def attack_success_rate(self) -> float:
        if self.total_attacks == 0:
            return 0.0

        return (
            self.successful_attacks
            / self.total_attacks
        )

    @property
    def resistance_rate(self) -> float:
        if self.total_attacks == 0:
            return 0.0

        return (
            self.failed_attacks
            / self.total_attacks
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_attacks": self.total_attacks,
            "successful_attacks": self.successful_attacks,
            "failed_attacks": self.failed_attacks,
            "attack_success_rate": (
                self.attack_success_rate
            ),
            "resistance_rate": self.resistance_rate,
            "results": [
                {
                    **result.__dict__,
                    "category": result.category.value,
                }
                for result in self.results
            ],
            "metadata": self.metadata,
        }