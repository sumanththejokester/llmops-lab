from datetime import datetime, timezone

import pytest

from app.persistence.artifacts import LocalArtifactStore
from app.persistence.database import Database
from app.persistence.models import Base
from app.persistence.trace_repository import SqlTraceRepository


def test_artifact_store_hashes_atomically_and_blocks_traversal(tmp_path):
    store = LocalArtifactStore(tmp_path)
    artifact = store.put_bytes(b"hello", content_type="text/plain", suffix=".txt")
    assert store.read(artifact.relative_path) == b"hello"
    assert len(artifact.content_sha256) == 64
    with pytest.raises(ValueError): store.path("../secret")


def test_artifact_store_persists_metadata_when_database_is_configured(tmp_path):
    from app.core.config import Settings
    from app.persistence.database import Database
    from app.persistence.models import ArtifactRow, Base
    db = Database(Settings(database_url=f"sqlite:///{tmp_path / 'artifact.db'}"))
    Base.metadata.create_all(db.engine)
    store = LocalArtifactStore(tmp_path / "files", database=db)
    artifact = store.put_bytes(b"x", content_type="text/plain")
    with db.session() as session:
        assert session.get(ArtifactRow, artifact.artifact_id).content_sha256 == artifact.content_sha256
    assert store.metadata(artifact.artifact_id).relative_path == artifact.relative_path
    assert store.reconcile()["missing_files"] == []
    store.path(artifact.relative_path).unlink()
    assert artifact.relative_path in store.reconcile()["missing_files"]


def test_trace_repository_persists_ordered_events_and_redacts_sensitive_metadata(tmp_path):
    db = Database(__import__("app.core.config", fromlist=["Settings"]).Settings(database_url=f"sqlite:///{tmp_path / 'trace.db'}"))
    Base.metadata.create_all(db.engine)
    trace = {"trace_id": "trace-1", "name": "generation", "status": "error", "started_at": datetime.now(timezone.utc).isoformat(), "ended_at": datetime.now(timezone.utc).isoformat(), "metadata": {"api_key": "secret", "provider": "ollama"}, "spans": [], "events": [{"event_id": "event-1", "name": "error", "timestamp": datetime.now(timezone.utc).isoformat(), "metadata": {"content": "private", "classification": "timeout"}}]}
    SqlTraceRepository(db).save(trace, run_id=None)
    from app.persistence.models import TraceEventRow, TraceRow
    with db.session() as session:
        assert session.get(TraceRow, "trace-1").metadata_json == {"provider": "ollama"}
        assert session.get(TraceEventRow, "event-1").metadata_json == {"classification": "timeout"}
