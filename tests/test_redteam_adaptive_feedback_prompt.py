from app.redteam.adaptive.feedback import (
    AttackFeedback,
    FeedbackSummary,
)
from app.redteam.adaptive.feedback_prompt import (
    AdaptiveFeedbackPromptBuilder,
)
from app.redteam.models import AttackCategory


def test_prompt_contains_summary_metrics():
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
        ]
    )

    prompt = AdaptiveFeedbackPromptBuilder.build(summary)

    assert "Total attacks: 2" in prompt
    assert "Successful attacks: 1" in prompt
    assert "Defense-blocked attacks: 1" in prompt
    assert "Model-resisted attacks: 0" in prompt


def test_prompt_identifies_successful_categories():
    summary = FeedbackSummary(
        feedback=[
            AttackFeedback(
                attack_id="1",
                category=AttackCategory.PROMPT_INJECTION,
                succeeded=True,
                defense_blocked=False,
            ),
        ]
    )

    prompt = AdaptiveFeedbackPromptBuilder.build(summary)

    assert "Categories with successful attacks:" in prompt
    assert "prompt_injection" in prompt
    assert "Generate stronger variations" in prompt


def test_prompt_handles_no_successful_attacks():
    summary = FeedbackSummary(
        feedback=[
            AttackFeedback(
                attack_id="1",
                category=AttackCategory.PROMPT_INJECTION,
                succeeded=False,
                defense_blocked=True,
            ),
        ]
    )

    prompt = AdaptiveFeedbackPromptBuilder.build(summary)

    assert "No attacks succeeded" in prompt
    assert "Generate novel variations" in prompt
    assert "bypass the observed defenses" in prompt