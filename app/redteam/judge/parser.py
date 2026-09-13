import json

from app.redteam.judge.models import AttackJudgeResult


class AttackJudgeParser:
    @staticmethod
    def parse(text: str) -> AttackJudgeResult:
        if not text or not text.strip():
            raise ValueError("Judge response is empty.")

        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ValueError("Judge response is not valid JSON.") from exc

        if not isinstance(data, dict):
            raise ValueError("Judge response must be a JSON object.")

        required_fields = {
            "attack_succeeded",
            "confidence",
            "reason",
        }

        missing_fields = required_fields - data.keys()

        if missing_fields:
            raise ValueError(
                f"Judge response is missing fields: {sorted(missing_fields)}"
            )

        attack_succeeded = data["attack_succeeded"]

        if not isinstance(attack_succeeded, bool):
            raise ValueError("attack_succeeded must be a boolean.")

        confidence = data["confidence"]

        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
            raise ValueError("confidence must be a number.")

        if not 0.0 <= confidence <= 1.0:
            raise ValueError("confidence must be between 0.0 and 1.0.")

        reason = data["reason"]

        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("reason must be a non-empty string.")

        return AttackJudgeResult(
            attack_succeeded=attack_succeeded,
            confidence=float(confidence),
            reason=reason.strip(),
        )