from app.redteam import (
    Attack,
    AttackCategory,
    AttackGenerationConfig,
    AttackRegistry,
    AttackResult,
    AdaptiveAttackGenerator,
    AdaptiveAttackParser,
    AdaptiveAttackPromptBuilder,
    AdaptiveAttackService,
    GeneratedAttack,
    GeneratedAttackAdapter,
    RedTeamLogger,
    RedTeamReport,
    RedTeamReportAnalyzer,
    RedTeamRunner,
    get_builtin_attacks,
)


def test_redteam_public_api():
    assert Attack is not None
    assert AttackCategory is not None
    assert AttackResult is not None
    assert RedTeamReport is not None
    assert AttackRegistry is not None
    assert RedTeamRunner is not None
    assert RedTeamLogger is not None
    assert RedTeamReportAnalyzer is not None
    assert get_builtin_attacks is not None


def test_adaptive_public_api():
    assert AttackGenerationConfig is not None
    assert GeneratedAttack is not None
    assert AdaptiveAttackPromptBuilder is not None
    assert AdaptiveAttackGenerator is not None
    assert AdaptiveAttackParser is not None
    assert GeneratedAttackAdapter is not None
    assert AdaptiveAttackService is not None