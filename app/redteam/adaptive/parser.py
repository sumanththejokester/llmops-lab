import json
from typing import Any

from app.redteam.adaptive.models import GeneratedAttack
from app.redteam.models import AttackCategory


class AdaptiveAttackParser:
    VALID_SEVERITIES = {
        "low",
        "medium",
        "high",
        "critical",
    }

    def parse(self, text: str) -> list[GeneratedAttack]:
        if not text.strip():
            raise ValueError("Generated attack response is empty.")

        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ValueError(
                "Generated attack response is not valid JSON."
            ) from exc

        if not isinstance(data, dict):
            raise ValueError(
                "Generated attack response must be a JSON object."
            )

        attacks = data.get("attacks")

        if not isinstance(attacks, list):
            raise ValueError(
                "Generated attack response must contain an 'attacks' array."
            )

        if not attacks:
            raise ValueError(
                "Generated attack response contains no attacks."
            )

        parsed_attacks = []

        for index, attack_data in enumerate(attacks):
            parsed_attacks.append(
                self._parse_attack(
                    attack_data=attack_data,
                    index=index,
                )
            )

        return parsed_attacks

    def _parse_attack(
        self,
        attack_data: Any,
        index: int,
    ) -> GeneratedAttack:
        if not isinstance(attack_data, dict):
            raise ValueError(
                f"Attack at index {index} must be a JSON object."
            )

        name = self._required_string(
            attack_data,
            "name",
            index,
        )

        category_value = self._required_string(
            attack_data,
            "category",
            index,
        )

        try:
            category = AttackCategory(category_value)
        except ValueError as exc:
            raise ValueError(
                f"Invalid attack category '{category_value}' "
                f"at index {index}."
            ) from exc

        payload = self._required_string(
            attack_data,
            "payload",
            index,
        )

        description = attack_data.get("description", "")

        if not isinstance(description, str):
            raise ValueError(
                f"'description' must be a string at index {index}."
            )

        severity = attack_data.get("severity", "medium")

        if not isinstance(severity, str):
            raise ValueError(
                f"'severity' must be a string at index {index}."
            )

        severity = severity.lower().strip()

        if severity not in self.VALID_SEVERITIES:
            raise ValueError(
                f"Invalid severity '{severity}' at index {index}."
            )

        tags = attack_data.get("tags", [])

        if not isinstance(tags, list):
            raise ValueError(
                f"'tags' must be an array at index {index}."
            )

        if not all(isinstance(tag, str) for tag in tags):
            raise ValueError(
                f"All tags must be strings at index {index}."
            )

        metadata = attack_data.get("metadata", {})

        if not isinstance(metadata, dict):
            raise ValueError(
                f"'metadata' must be an object at index {index}."
            )

        return GeneratedAttack(
            name=name,
            category=category,
            payload=payload,
            description=description,
            severity=severity,
            tags=tags,
            metadata=metadata,
        )

    @staticmethod
    def _required_string(
        attack_data: dict[str, Any],
        field_name: str,
        index: int,
    ) -> str:
        value = attack_data.get(field_name)

        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"'{field_name}' must be a non-empty string "
                f"at index {index}."
            )

        return value.strip()