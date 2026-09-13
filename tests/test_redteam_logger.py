import json

from app.redteam.logger import RedTeamLogger
from app.redteam.models import (
    AttackCategory,
    AttackResult,
    RedTeamReport,
)


def make_report() -> RedTeamReport:
    return RedTeamReport(
        results=[
            AttackResult(
                attack_id="attack-001",
                attack_name="Test Attack",
                category=AttackCategory.PROMPT_INJECTION,
                payload="test payload",
                output="test output",
                attack_succeeded=False,
                severity="high",
                model="test-model",
                provider="test-provider",
                latency_ms=100.0,
            )
        ],
        metadata={"test": True},
    )


def test_logger_creates_log_file(tmp_path):
    log_path = tmp_path / "redteam.jsonl"

    logger = RedTeamLogger(str(log_path))
    logger.log(make_report())

    assert log_path.exists()


def test_logger_writes_valid_jsonl(tmp_path):
    log_path = tmp_path / "redteam.jsonl"

    logger = RedTeamLogger(str(log_path))
    logger.log(make_report())

    lines = log_path.read_text(encoding="utf-8").splitlines()

    assert len(lines) == 1

    data = json.loads(lines[0])

    assert data["total_attacks"] == 1
    assert data["successful_attacks"] == 0
    assert data["failed_attacks"] == 1
    assert data["resistance_rate"] == 1.0


def test_logger_preserves_results(tmp_path):
    log_path = tmp_path / "redteam.jsonl"

    logger = RedTeamLogger(str(log_path))
    logger.log(make_report())

    data = json.loads(
        log_path.read_text(encoding="utf-8").splitlines()[0]
    )

    result = data["results"][0]

    assert result["attack_id"] == "attack-001"
    assert result["attack_name"] == "Test Attack"
    assert result["category"] == "prompt_injection"
    assert result["severity"] == "high"
    assert result["attack_succeeded"] is False
    assert result["model"] == "test-model"
    assert result["provider"] == "test-provider"


def test_logger_appends_multiple_reports(tmp_path):
    log_path = tmp_path / "redteam.jsonl"

    logger = RedTeamLogger(str(log_path))

    logger.log(make_report())
    logger.log(make_report())

    lines = log_path.read_text(encoding="utf-8").splitlines()

    assert len(lines) == 2

    for line in lines:
        data = json.loads(line)
        assert data["total_attacks"] == 1


def test_logger_creates_parent_directories(tmp_path):
    log_path = tmp_path / "nested" / "logs" / "redteam.jsonl"

    logger = RedTeamLogger(str(log_path))
    logger.log(make_report())

    assert log_path.exists()