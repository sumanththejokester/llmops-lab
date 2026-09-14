from app.dashboard.redteam_data import (
    load_latest_redteam_report,
    load_redteam_reports,
    summarize_redteam_report,
)


def test_load_redteam_reports(tmp_path):
    path = tmp_path / "reports.jsonl"

    path.write_text(
        '{"total_attacks": 2}\n'
        '{"total_attacks": 3}\n',
        encoding="utf-8",
    )

    reports = load_redteam_reports(path)

    assert len(reports) == 2
    assert reports[-1]["total_attacks"] == 3


def test_load_redteam_reports_ignores_invalid_json(tmp_path):
    path = tmp_path / "reports.jsonl"

    path.write_text(
        '{"total_attacks": 2}\n'
        'not valid json\n',
        encoding="utf-8",
    )

    reports = load_redteam_reports(path)

    assert len(reports) == 1
    assert reports[0]["total_attacks"] == 2


def test_load_latest_redteam_report(tmp_path):
    path = tmp_path / "reports.jsonl"

    path.write_text(
        '{"total_attacks": 2}\n'
        '{"total_attacks": 6}\n',
        encoding="utf-8",
    )

    report = load_latest_redteam_report(path)

    assert report["total_attacks"] == 6


def test_load_latest_redteam_report_missing_file(tmp_path):
    path = tmp_path / "missing.jsonl"

    report = load_latest_redteam_report(path)

    assert report == {}


def test_summarize_redteam_report():
    report = {
        "total_attacks": 6,
        "successful_attacks": 5,
        "failed_attacks": 1,
        "attack_success_rate": 5 / 6,
        "resistance_rate": 1 / 6,
        "defense_blocked_attacks": 0,
        "model_resisted_attacks": 1,
        "defense_block_rate": 0.0,
        "model_resistance_rate": 1 / 6,
        "results": [],
        "metadata": {
            "model": "qwen3:4b",
        },
    }

    summary = summarize_redteam_report(report)

    assert summary["total_attacks"] == 6
    assert summary["successful_attacks"] == 5
    assert summary["resistance_rate"] == 1 / 6
    assert summary["metadata"]["model"] == "qwen3:4b"