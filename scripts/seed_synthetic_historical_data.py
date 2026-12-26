"""Create the small, non-sensitive historical fixtures used by deterministic CI.

Runtime ``data/`` is intentionally ignored because it can contain private
uploads and model output.  These fixtures make the historical dashboard and
migration tests reproducible without checking runtime data into the repo.
Existing files are never overwritten, so the helper is safe to run locally.
"""
from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def write_json(path: Path, payload: object) -> None:
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, content: str) -> None:
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def main() -> None:
    write_json(
        DATA / "runs/runs.jsonl",
        {"run_id": "ci-run-1", "started_at": "2026-01-01T00:00:00+00:00", "status": "success"},
    )
    runs = DATA / "runs/runs.jsonl"
    if not runs.exists():
        runs.parent.mkdir(parents=True, exist_ok=True)
        runs.write_text(
            '{"run_id":"ci-run-1","started_at":"2026-01-01T00:00:00+00:00","status":"success"}\n',
            encoding="utf-8",
        )
    write_text(DATA / "runs/multi_model_benchmark.jsonl", "{}\n")
    write_text(DATA / "evaluations/evaluations.jsonl", "{}\n")
    write_json(DATA / "chat/history.json", [])
    write_json(DATA / "rag_chats/history.json", {"conversations": []})
    write_json(DATA / "datasets/ci-fixture.json", {"dataset_id": "ci-fixture", "name": "CI fixture", "cases": []})
    write_json(
        DATA / "evaluation/judge_calibration.json",
        [
            {"case_id": "capital_correct", "expected_score": 1.0},
            *[{"case_id": f"ci_case_{index}", "expected_score": 0.5} for index in range(2, 9)],
        ],
    )
    write_json(DATA / "regression/baseline.json", {"regression_smoke-1.0-1": 0.30})
    write_json(
        DATA / "regression/baseline_pass_report.json",
        {"passed": True, "total_cases": 1, "passed_cases": 1, "failed_cases": 0},
    )
    write_json(DATA / "regression/baseline_fail_report.json", {"passed": False})
    write_text(DATA / "redteam/redteam_report.jsonl", "{}\n")
    write_text(DATA / "redteam/multi_model_redteam.jsonl", "{}\n")
    write_json(DATA / "agents/latest_evaluation.json", {})
    write_text(DATA / "uploads/ci-fixture.txt", "synthetic CI artifact\n")


if __name__ == "__main__":
    main()
