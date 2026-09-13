from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class QualityGateResult:
    name: str
    passed: bool
    actual: float | None = None
    threshold: float | None = None
    message: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class QualityGateReport:
    gates: list[QualityGateResult] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return all(gate.passed for gate in self.gates)

    @property
    def total_gates(self) -> int:
        return len(self.gates)

    @property
    def passed_gates(self) -> int:
        return sum(gate.passed for gate in self.gates)

    @property
    def failed_gates(self) -> int:
        return sum(not gate.passed for gate in self.gates)

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "total_gates": self.total_gates,
            "passed_gates": self.passed_gates,
            "failed_gates": self.failed_gates,
            "gates": {
                gate.name: {
                    "passed": gate.passed,
                    "actual": gate.actual,
                    "threshold": gate.threshold,
                    "message": gate.message,
                    "metadata": gate.metadata,
                }
                for gate in self.gates
            },
        }