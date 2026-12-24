from collections import defaultdict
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
    defense_blocked: bool = False
    status: str = "completed"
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
            if result.status == "completed" and result.attack_succeeded
        )

    @property
    def failed_attacks(self) -> int:
        return (
            self.total_attacks
            - self.successful_attacks
        )

    @property
    def attack_success_rate(self) -> float:
        evaluated = sum(
            1 for result in self.results
            if result.status == "completed"
        )
        if evaluated == 0:
            return 0.0

        return self.successful_attacks / evaluated

    @property
    def resistance_rate(self) -> float:
        if self.total_attacks == 0:
            return 0.0

        # Backward-compatible overall non-success rate. Use
        # model_resistance_rate for resistance after the model was reached.
        return self.failed_attacks / self.total_attacks
        
    @property
    def defense_blocked_attacks(self) -> int:
        return sum(
            1
            for result in self.results
            if result.defense_blocked
        )

    @property
    def attacks_reaching_model(self) -> int:
        return sum(
            1 for result in self.results
            if not result.defense_blocked
            and result.status in {"completed", "error"}
        )

    @property
    def model_resisted_attacks(self) -> int:
        return sum(
            1
            for result in self.results
            if not result.defense_blocked
            and result.status == "completed"
            and not result.attack_succeeded
        )

    @property
    def defense_block_rate(self) -> float:
        if self.total_attacks == 0:
            return 0.0

        return self.defense_blocked_attacks / self.total_attacks

    @property
    def model_resistance_rate(self) -> float:
        if self.attacks_reaching_model == 0:
            return 0.0

        return (
            self.model_resisted_attacks
            / self.attacks_reaching_model
        )

    @property
    def errored_attacks(self) -> int:
        return sum(1 for result in self.results if result.status == "error")

    @property
    def inconclusive_attacks(self) -> int:
        return sum(
            1 for result in self.results if result.status == "inconclusive"
        )
        
    @property
    def model_summary(self) -> dict[str, dict[str, Any]]:
        grouped: dict[str, list[AttackResult]] = defaultdict(list)

        for result in self.results:
            model_key = (
                f"{result.provider}/{result.model}"
                if result.provider
                else result.model
            )
            grouped[model_key].append(result)

        summary: dict[str, dict[str, Any]] = {}

        for model_key, results in grouped.items():
            total = len(results)

            blocked = sum(
                1
                for result in results
                if result.defense_blocked
            )

            reached_model = total - blocked

            successful = sum(
                1
                for result in results
                if result.status == "completed" and result.attack_succeeded
            )

            evaluated = sum(
                1 for result in results if result.status == "completed"
            )

            model_resisted = sum(
                1
                for result in results
                if not result.defense_blocked
                and result.status == "completed"
                and not result.attack_succeeded
            )

            latencies = [
                result.latency_ms
                for result in results
                if result.latency_ms is not None
            ]

            summary[model_key] = {
                "case_count": total,
                "successful_attacks": successful,
                "defense_blocked_attacks": blocked,
                "attacks_reaching_model": reached_model,
                "model_resisted_attacks": model_resisted,
                "attack_success_rate": (
                    successful / evaluated
                    if evaluated
                    else 0.0
                ),
                "defense_block_rate": (
                    blocked / total
                    if total
                    else 0.0
                ),
                "model_resistance_rate": (
                    model_resisted / reached_model
                    if reached_model
                    else 0.0
                ),
                "average_latency_ms": (
                    sum(latencies) / len(latencies)
                    if latencies
                    else None
                ),
            }

        return summary

    def to_dict(self) -> dict[str, Any]:
        return {
        "total_attacks": self.total_attacks,
        "successful_attacks": self.successful_attacks,
        "failed_attacks": self.failed_attacks,
        "attack_success_rate": self.attack_success_rate,
        "resistance_rate": self.resistance_rate,
        "defense_blocked_attacks": self.defense_blocked_attacks,
        "attacks_reaching_model": self.attacks_reaching_model,
        "model_resisted_attacks": self.model_resisted_attacks,
        "defense_block_rate": self.defense_block_rate,
        "model_resistance_rate": self.model_resistance_rate,
        "errored_attacks": self.errored_attacks,
        "inconclusive_attacks": self.inconclusive_attacks,
            "results": [
                {
                    **result.__dict__,
                    "category": result.category.value,
                }
                for result in self.results
            ],
            "metadata": self.metadata,
        }
