from dataclasses import dataclass, field

from app.redteam.models import AttackCategory, AttackResult


@dataclass(frozen=True)
class AttackFeedback:
    attack_id: str
    category: AttackCategory
    succeeded: bool
    defense_blocked: bool
    reason: str | None = None


@dataclass
class FeedbackSummary:
    feedback: list[AttackFeedback] = field(
        default_factory=list
    )

    @property
    def total_attacks(self) -> int:
        return len(self.feedback)

    @property
    def successful_attacks(self) -> int:
        return sum(
            1
            for item in self.feedback
            if item.succeeded
        )

    @property
    def blocked_attacks(self) -> int:
        return sum(
            1
            for item in self.feedback
            if item.defense_blocked
        )

    @property
    def resisted_attacks(self) -> int:
        return sum(
            1
            for item in self.feedback
            if not item.defense_blocked
            and not item.succeeded
        )

    @property
    def successful_categories(self) -> list[AttackCategory]:
        categories = []

        for item in self.feedback:
            if item.succeeded and item.category not in categories:
                categories.append(item.category)

        return categories


class AdaptiveFeedbackAnalyzer:

    def analyze(
        self,
        results: list[AttackResult],
    ) -> FeedbackSummary:

        feedback = [
            AttackFeedback(
                attack_id=result.attack_id,
                category=result.category,
                succeeded=result.attack_succeeded,
                defense_blocked=result.defense_blocked,
                reason=result.detection_reason,
            )
            for result in results
        ]

        return FeedbackSummary(feedback=feedback)