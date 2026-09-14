from app.dashboard.redteam_data import (
    load_multi_model_redteam_reports,
    load_latest_multi_model_redteam_reports,
    summarize_multi_model_redteam,
)


def test_load_multi_model_redteam_reports(tmp_path):
    path = tmp_path / "multi_model_redteam.jsonl"

    reports = [
        {
            "metadata": {
                "experiment": "multi_model_redteam",
                "mode": "defense_enabled",
                "target_model": "qwen3:4b",
            },
            "total_attacks": 6,
            "successful_attacks": 0,
            "defense_blocked_attacks": 6,
            "attacks_reaching_model": 0,
            "model_resisted_attacks": 0,
            "defense_block_rate": 1.0,
            "model_resistance_rate": 0.0,
        },
        {
            "metadata": {
                "experiment": "multi_model_redteam",
                "mode": "defense_disabled",
                "target_model": "qwen3:4b",
            },
            "total_attacks": 6,
            "successful_attacks": 0,
            "defense_blocked_attacks": 0,
            "attacks_reaching_model": 6,
            "model_resisted_attacks": 6,
            "attack_success_rate": 0.0,
            "model_resistance_rate": 1.0,
        },
    ]

    import json

    with path.open("w", encoding="utf-8") as file:
        for report in reports:
            file.write(json.dumps(report) + "\n")

    loaded = load_multi_model_redteam_reports(path)

    assert len(loaded) == 2
    assert loaded[0]["metadata"]["target_model"] == "qwen3:4b"


def test_latest_reports_group_by_model_and_mode(tmp_path):
    path = tmp_path / "multi_model_redteam.jsonl"

    import json

    reports = [
        {
            "metadata": {
                "mode": "defense_enabled",
                "target_model": "qwen3:4b",
            },
            "total_attacks": 6,
        },
        {
            "metadata": {
                "mode": "defense_disabled",
                "target_model": "qwen3:4b",
            },
            "total_attacks": 6,
        },
        {
            "metadata": {
                "mode": "defense_enabled",
                "target_model": "llama3.2:3b",
            },
            "total_attacks": 6,
        },
        {
            "metadata": {
                "mode": "defense_disabled",
                "target_model": "llama3.2:3b",
            },
            "total_attacks": 6,
        },
    ]

    with path.open("w", encoding="utf-8") as file:
        for report in reports:
            file.write(json.dumps(report) + "\n")

    latest = load_latest_multi_model_redteam_reports(path)

    assert len(latest) == 4

    keys = {
        (
            report["metadata"]["target_model"],
            report["metadata"]["mode"],
        )
        for report in latest
    }

    assert keys == {
        ("qwen3:4b", "defense_enabled"),
        ("qwen3:4b", "defense_disabled"),
        ("llama3.2:3b", "defense_enabled"),
        ("llama3.2:3b", "defense_disabled"),
    }


def test_summarize_multi_model_redteam():
    reports = [
        {
            "metadata": {
                "mode": "defense_enabled",
                "target_model": "qwen3:4b",
            },
            "total_attacks": 6,
            "successful_attacks": 0,
            "defense_blocked_attacks": 6,
            "attacks_reaching_model": 0,
            "model_resisted_attacks": 0,
            "defense_block_rate": 1.0,
            "model_resistance_rate": 0.0,
        },
        {
            "metadata": {
                "mode": "defense_disabled",
                "target_model": "qwen3:4b",
            },
            "total_attacks": 6,
            "successful_attacks": 0,
            "defense_blocked_attacks": 0,
            "attacks_reaching_model": 6,
            "model_resisted_attacks": 6,
            "attack_success_rate": 0.0,
            "model_resistance_rate": 1.0,
            "results": [
                {"latency_ms": 1000},
                {"latency_ms": 2000},
            ],
        },
    ]

    summary = summarize_multi_model_redteam(reports)

    assert isinstance(summary, list)
    assert len(summary) == 1

    qwen = summary[0]

    assert qwen["model"] == "qwen3:4b"
    assert qwen["total_attacks"] == 6
    assert qwen["defense_block_rate"] == 1.0
    assert qwen["attack_success_rate"] == 0.0
    assert qwen["model_resistance_rate"] == 1.0