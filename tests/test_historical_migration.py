from pathlib import Path

from scripts.migrate_file_storage import audit_sources, discover_sources


def test_historical_sources_are_classified_and_validated():
    root = Path(__file__).parents[1]
    report = audit_sources(root)
    assert report["conflicts"] == 0
    families = {family for _, family in discover_sources(root)}
    assert {
        "chat_conversations",
        "rag_conversations",
        "datasets",
        "runs",
        "benchmarks",
        "evaluations",
        "judge_calibration",
        "red_team_results",
        "regression_results",
        "agent_trajectories",
        "artifacts",
    } <= families
