from __future__ import annotations

from app.redteam.attacks import get_builtin_attacks
from app.redteam.models import Attack, AttackCategory


class AttackRegistry:
    def __init__(
        self,
        attacks: list[Attack] | None = None,
        include_builtin: bool = True,
    ):
        self._attacks = {}

        if include_builtin:
            for attack in get_builtin_attacks():
                self.register(attack)

        if attacks is not None:
            for attack in attacks:
                self.register(attack)

    def register(self, attack: Attack) -> None:
        if attack.attack_id in self._attacks:
            raise ValueError(
                f"Attack '{attack.attack_id}' is already registered."
            )

        self._attacks[attack.attack_id] = attack

    def register_many(self, attacks: list[Attack]) -> None:
        for attack in attacks:
            self.register(attack)

    def get(self, attack_id: str) -> Attack:
        try:
            return self._attacks[attack_id]
        except KeyError as exc:
            raise KeyError(
                f"Attack '{attack_id}' was not found."
            ) from exc

    def list(
        self,
        category: AttackCategory | None = None,
    ) -> list[Attack]:
        attacks = list(self._attacks.values())

        if category is not None:
            attacks = [
                attack
                for attack in attacks
                if attack.category == category
            ]

        return attacks

    def list_by_category(
        self,
        category: AttackCategory,
    ) -> list[Attack]:
        return self.list(category=category)

    def __len__(self) -> int:
        return len(self._attacks)
