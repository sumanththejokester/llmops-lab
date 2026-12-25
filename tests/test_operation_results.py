from app.core.config import Settings
from app.persistence.database import Database
from app.persistence.models import Base, OperationResultRow
from app.persistence.operation_results import SqlOperationResultRepository


def test_operation_result_repository_preserves_roles_and_metrics(tmp_path):
    db = Database(Settings(database_url=f"sqlite:///{tmp_path / 'results.db'}"))
    Base.metadata.create_all(db.engine)
    SqlOperationResultRepository(db).save("redteam", {"benchmark_id": "r1", "provider": "ollama", "model": "qwen3:4b", "judge_provider": "ollama", "judge_model": "qwen3:4b", "aggregate_score": 0.8, "trace_id": "t1"})
    with db.session() as session:
        row = session.get(OperationResultRow, "r1")
        assert row.target_provider == "ollama" and row.judge_model == "qwen3:4b"
        assert row.metrics["aggregate_score"] == 0.8
