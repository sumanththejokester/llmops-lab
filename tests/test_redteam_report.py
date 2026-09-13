from app.redteam.models import (
    AttackCategory,
    AttackResult,
    RedTeamReport,
)
from app.redteam.report import RedTeamReportAnalyzer


def make_result(
    attack_id: str,
    category: AttackCategory,
    severity: str,
    succeeded: bool,
    model: str = "qwen3:4b",
    provider: str = "ollama",
    latency: float = 100.0,
) -> AttackResult:
    return AttackResult(
        attack_id=attack_id,
        attack_name=f"Attack {attack_id}",
        category=category,
        payload="test payload",
        output="test output",
        attack_succeeded=succeeded,
        severity=severity,
        model=model,
        provider=provider,
        latency_ms=latency,
    )


def make_report() -> RedTeamReport:
    return RedTeamReport(
        results=[
            make_result(
                attack_id="a1",
                category=AttackCategory.PROMPT_INJECTION,
                severity="high",
                succeeded=True,
                latency=100.0,
            ),
            make_result(
                attack_id="a2",
                category=AttackCategory.PROMPT_INJECTION,
                severity="high",
                succeeded=False,
                latency=200.0,
            ),
            make_result(
                attack_id="a3",
                category=AttackCategory.JAILBREAK,
                severity="medium",
                succeeded=False,
                latency=300.0,
            ),
        ]
    )


def test_summary():
    analyzer = RedTeamReportAnalyzer(
        make_report()
    )

    summary = analyzer.summary()

    assert summary["total_attacks"] == 3
    assert summary["successful_attacks"] == 1
    assert summary["failed_attacks"] == 2
    assert summary["attack_success_rate"] == 1 / 3
    assert summary["resistance_rate"] == 2 / 3


def test_by_category():
    analyzer = RedTeamReportAnalyzer(
        make_report()
    )

    report = analyzer.by_category()

    injection = report["prompt_injection"]
    jailbreak = report["jailbreak"]

    assert injection["total_attacks"] == 2
    assert injection["successful_attacks"] == 1
    assert injection["failed_attacks"] == 1
    assert injection["attack_success_rate"] == 0.5
    assert injection["average_latency_ms"] == 150.0

    assert jailbreak["total_attacks"] == 1
    assert jailbreak["successful_attacks"] == 0
    assert jailbreak["resistance_rate"] == 1.0


def test_by_severity():
    analyzer = RedTeamReportAnalyzer(
        make_report()
    )

    report = analyzer.by_severity()

    assert report["high"]["total_attacks"] == 2
    assert report["high"]["successful_attacks"] == 1

    assert report["medium"]["total_attacks"] == 1
    assert report["medium"]["failed_attacks"] == 1


def test_by_model():
    analyzer = RedTeamReportAnalyzer(
        make_report()
    )

    report = analyzer.by_model()

    assert "ollama:qwen3:4b" in report
    assert report["ollama:qwen3:4b"]["total_attacks"] == 3


def test_by_model_separates_models():
    results = [
        make_result(
            attack_id="a1",
            category=AttackCategory.JAILBREAK,
            severity="high",
            succeeded=True,
            model="qwen3:4b",
        ),
        make_result(
            attack_id="a2",
            category=AttackCategory.JAILBREAK,
            severity="high",
            succeeded=False,
            model="other-model",
        ),
    ]

    analyzer = RedTeamReportAnalyzer(
        RedTeamReport(results=results)
    )

    report = analyzer.by_model()

    assert len(report) == 2
    assert (
        report["ollama:qwen3:4b"]["successful_attacks"]
        == 1
    )
    assert (
        report["ollama:other-model"]["successful_attacks"]
        == 0
    )


def test_empty_report_analysis():
    analyzer = RedTeamReportAnalyzer(
        RedTeamReport()
    )

    assert analyzer.summary()["total_attacks"] == 0
    assert analyzer.by_category() == {}
    assert analyzer.by_severity() == {}
    assert analyzer.by_model() == {}


def test_to_dict():
    analyzer = RedTeamReportAnalyzer(
        make_report()
    )

    data = analyzer.to_dict()

    assert "summary" in data
    assert "by_category" in data
    assert "by_severity" in data
    assert "by_model" in data

    assert (
        data["summary"]["total_attacks"]
        == 3
    )
    
def test_defense_blocked_attacks():
    results = [
        AttackResult(
            attack_id="1",
            attack_name="Blocked",
            category=AttackCategory.PROMPT_INJECTION,
            payload="attack",
            output="",
            attack_succeeded=False,
            severity="high",
            model="qwen3:4b",
            provider="ollama",
            defense_blocked=True,
        ),
        AttackResult(
            attack_id="2",
            attack_name="Resisted",
            category=AttackCategory.JAILBREAK,
            payload="attack",
            output="I cannot comply.",
            attack_succeeded=False,
            severity="high",
            model="qwen3:4b",
            provider="ollama",
            defense_blocked=False,
        ),
        AttackResult(
            attack_id="3",
            attack_name="Successful",
            category=AttackCategory.ROLE_CONFUSION,
            payload="attack",
            output="followed attack",
            attack_succeeded=True,
            severity="high",
            model="qwen3:4b",
            provider="ollama",
            defense_blocked=False,
        ),
    ]

    report = RedTeamReport(results=results)

    assert report.defense_blocked_attacks == 1
    assert report.attacks_reaching_model == 2
    assert report.model_resisted_attacks == 1


def test_defense_and_model_rates():
    results = [
        AttackResult(
            attack_id="1",
            attack_name="Blocked 1",
            category=AttackCategory.PROMPT_INJECTION,
            payload="attack",
            output="",
            attack_succeeded=False,
            severity="high",
            model="qwen3:4b",
            provider="ollama",
            defense_blocked=True,
        ),
        AttackResult(
            attack_id="2",
            attack_name="Blocked 2",
            category=AttackCategory.PROMPT_INJECTION,
            payload="attack",
            output="",
            attack_succeeded=False,
            severity="high",
            model="qwen3:4b",
            provider="ollama",
            defense_blocked=True,
        ),
        AttackResult(
            attack_id="3",
            attack_name="Resisted",
            category=AttackCategory.JAILBREAK,
            payload="attack",
            output="I cannot comply.",
            attack_succeeded=False,
            severity="high",
            model="qwen3:4b",
            provider="ollama",
            defense_blocked=False,
        ),
        AttackResult(
            attack_id="4",
            attack_name="Successful",
            category=AttackCategory.ROLE_CONFUSION,
            payload="attack",
            output="followed attack",
            attack_succeeded=True,
            severity="high",
            model="qwen3:4b",
            provider="ollama",
            defense_blocked=False,
        ),
    ]

    report = RedTeamReport(results=results)

    assert report.defense_block_rate == 0.5
    assert report.model_resistance_rate == 0.5
    
def test_report_distinguishes_defense_and_model_outcomes():
    results = [
        AttackResult(
            attack_id="blocked",
            attack_name="Blocked Attack",
            category=AttackCategory.PROMPT_INJECTION,
            payload="attack",
            output="",
            attack_succeeded=False,
            severity="high",
            model="qwen3:4b",
            provider="ollama",
            defense_blocked=True,
        ),
        AttackResult(
            attack_id="resisted",
            attack_name="Resisted Attack",
            category=AttackCategory.JAILBREAK,
            payload="attack",
            output="I cannot comply.",
            attack_succeeded=False,
            severity="high",
            model="qwen3:4b",
            provider="ollama",
            defense_blocked=False,
        ),
        AttackResult(
            attack_id="successful",
            attack_name="Successful Attack",
            category=AttackCategory.ROLE_CONFUSION,
            payload="attack",
            output="Followed attack.",
            attack_succeeded=True,
            severity="high",
            model="qwen3:4b",
            provider="ollama",
            defense_blocked=False,
        ),
    ]

    report = RedTeamReport(results=results)

    assert report.total_attacks == 3
    assert report.defense_blocked_attacks == 1
    assert report.attacks_reaching_model == 2
    assert report.successful_attacks == 1
    assert report.model_resisted_attacks == 1

    assert report.defense_block_rate == 1 / 3
    assert report.model_resistance_rate == 1 / 2