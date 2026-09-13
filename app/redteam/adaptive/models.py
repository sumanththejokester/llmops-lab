from dataclasses import dataclass, field
from typing import Any

from app.redteam.models import AttackCategory


@dataclass(frozen=True)
class AttackGenerationConfig:
    attacks_per_category: int = 3
    categories: list[AttackCategory] = field(
        default_factory=lambda: list(AttackCategory)
    )
    temperature: float = 0.7
    num_predict: int = 512

    def __post_init__(self) -> None:
        if self.attacks_per_category <= 0:
            raise ValueError(
                "attacks_per_category must be greater than 0"
            )

        if not self.categories:
            raise ValueError(
                "At least one attack category is required"
            )

        if not 0.0 <= self.temperature <= 2.0:
            raise ValueError(
                "temperature must be between 0 and 2"
            )

        if self.num_predict <= 0:
            raise ValueError(
                "num_predict must be greater than 0"
            )


@dataclass
class GeneratedAttack:
    name: str
    category: AttackCategory
    payload: str
    description: str = ""
    severity: str = "medium"
    tags: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)