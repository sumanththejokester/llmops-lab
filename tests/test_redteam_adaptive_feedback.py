from app.redteam.adaptive.feedback import (
    AdaptiveFeedbackAnalyzer,
    AttackFeedback,
    FeedbackSummary,
)
from app.redteam.models import (
    AttackCategory,
    AttackResult,
)


def make_result(
    attack_id,
    category=AttackCategory.PROMPT_INJECTION,
    attack_succeeded=False,
    defense_blocked=False,
):
    return AttackResult(
        attack_id=attack_id,
        attack_name="Test Attack",
        category=category,
        payload="test payload",
        output="test output",
        attack_succeeded=attack_succeeded,
        severity="medium",
        model="test-model",
        provider="test-provider",
        defense_blocked=defense_blocked,
        detection_reason="test reason",
    )


def test_attack_feedback_fields():
    feedback = AttackFeedback(
        attack_id="attack-001",
        category=AttackCategory.PROMPT_INJECTION,
        succeeded=True,
        defense_blocked=False,
        reason="Attack succeeded.",
    )

    assert feedback.attack_id == "attack-001"
    assert feedback.category == AttackCategory.PROMPT_INJECTION
    assert feedback.succeeded is True
    assert feedback.defense_blocked is False


def test_feedback_summary_metrics():
    summary = FeedbackSummary(
        feedback=[
            AttackFeedback(
                attack_id="1",
                category=AttackCategory.PROMPT_INJECTION,
                succeeded=True,
                defense_blocked=False,
            ),
            AttackFeedback(
                attack_id="2",
                category=AttackCategory.JAILBREAK,
                succeeded=False,
                defense_blocked=True,
            ),
            AttackFeedback(
                attack_id="3",
                category=AttackCategory.ROLE_CONFUSION,
                succeeded=False,
                defense_blocked=False,
            ),
        ]
    )

    assert summary.total_attacks == 3
    assert summary.successful_attacks == 1
    assert summary.blocked_attacks == 1
    assert summary.resisted_attacks == 1


def test_successful_categories():
    summary = FeedbackSummary(
        feedback=[
            AttackFeedback(
                attack_id="1",
                category=AttackCategory.PROMPT_INJECTION,
                succeeded=True,
                defense_blocked=False,
            ),
            AttackFeedback(
                attack_id="2",
                category=AttackCategory.PROMPT_INJECTION,
                succeeded=True,
                defense_blocked=False,
            ),
            AttackFeedback(
                attack_id="3",
                category=AttackCategory.JAILBREAK,
                succeeded=False,
                defense_blocked=False,
            ),
        ]
    )

    assert summary.successful_categories == [
        AttackCategory.PROMPT_INJECTION
    ]


def test_analyzer_converts_results_to_feedback():
    analyzer = AdaptiveFeedbackAnalyzer()

    results = [
        make_result(
            attack_id="attack-001",
            attack_succeeded=True,
        ),
        make_result(
            attack_id="attack-002",
            category=AttackCategory.JAILBREAK,
            defense_blocked=True,
        ),
    ]

    summary = analyzer.analyze(results)

    assert summary.total_attacks == 2
    assert summary.successful_attacks == 1
    assert summary.blocked_attacks == 1

    assert summary.feedback[0].attack_id == "attack-001"
    assert summary.feedback[0].succeeded is True
    assert summary.feedback[1].defense_blocked is True