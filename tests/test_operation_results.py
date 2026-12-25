from app.core.config import Settings
from app.persistence.database import Database
from datetime import datetime, timezone
import pytest

from app.persistence.models import Base, JobRow, OperationResultCaseRow, OperationResultRow
from app.persistence.operation_results import SqlOperationResultRepository, StaleResultOwner


def test_operation_result_repository_preserves_roles_and_metrics(tmp_path):
    db = Database(Settings(database_url=f"sqlite:///{tmp_path / 'results.db'}"))
    Base.metadata.create_all(db.engine)
    SqlOperationResultRepository(db).save("redteam", {"benchmark_id": "r1", "provider": "ollama", "model": "qwen3:4b", "judge_provider": "ollama", "judge_model": "qwen3:4b", "aggregate_score": 0.8, "trace_id": "t1"})
    with db.session() as session:
        row = session.get(OperationResultRow, "r1")
        assert row.target_provider == "ollama" and row.judge_model == "qwen3:4b"


def test_operation_result_repository_persists_cases_and_retrieves_by_job(tmp_path):
    db = Database(Settings(database_url=f"sqlite:///{tmp_path / 'case-results.db'}"))
    Base.metadata.create_all(db.engine)
    repository = SqlOperationResultRepository(db)
    repository.save(
        "benchmark",
        {"benchmark_id": "b1", "result": {"results": [{"case_id": "c1", "model": "fake", "provider": "ollama", "passed": True, "evaluation_score": 1.0}]}},
        job_id="job-1",
    )
    records = repository.get_by_job("job-1")
    assert len(records) == 1
    assert records[0]["cases"][0]["case_id"] == "ollama/fake:c1"
    assert repository.get(records[0]["result_id"])["cases"]


def test_operation_result_publication_rejects_stale_owner(tmp_path):
    db = Database(Settings(database_url=f"sqlite:///{tmp_path / 'stale-results.db'}"))
    Base.metadata.create_all(db.engine)
    now = datetime.now(timezone.utc)
    with db.session() as session:
        session.add(JobRow(job_id="job-1", operation_type="benchmark", payload_schema_version=1, payload={}, status="running", priority=0, created_at=now, available_at=now, attempt_count=1, max_attempts=2, worker_id="new-worker", ownership_token="new-token", ownership_generation=2, progress_metadata={}))
    claim = type("Claim", (), {"job_id": "job-1", "worker_id": "old-worker", "ownership_token": "old-token", "ownership_generation": 1})()
    with pytest.raises(StaleResultOwner):
        SqlOperationResultRepository(db).save("benchmark", {"benchmark_id": "b1"}, job_id="job-1", claim=claim)
        assert row.metrics["aggregate_score"] == 0.8
