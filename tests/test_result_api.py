from dataclasses import replace

from fastapi.testclient import TestClient

from app.api.dependencies import ApplicationContainer
from app.api.main import create_app
from app.core.config import Settings
from app.persistence.database import Database
from app.persistence.models import Base
from app.persistence.operation_results import SqlOperationResultRepository


def test_result_api_reads_authoritative_case_rows(tmp_path, monkeypatch):
    database = Database(Settings(database_url=f"sqlite:///{tmp_path / 'api-results.db'}"))
    Base.metadata.create_all(database.engine)
    SqlOperationResultRepository(database).save(
        "regression",
        {"result_id": "result-1", "results": [{"case_id": "c1", "score": 0.9, "passed": True}]},
    )
    from app.api.routes import results
    from app.core.config import settings
    monkeypatch.setattr(results, "settings", replace(settings, persistence_backend="postgresql"))
    container = ApplicationContainer(database=database)
    with TestClient(create_app(container)) as client:
        result = client.get("/api/v1/results/result-1")
        listing = client.get("/api/v1/results?limit=10")
    assert result.status_code == 200
    assert result.json()["cases"][0]["case_id"] == "c1"
    assert listing.json()["total"] == 1
    database.close()
