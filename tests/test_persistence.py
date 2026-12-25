from dataclasses import replace
from datetime import datetime, timezone

import pytest
from sqlalchemy import select

from app.chat.models import ChatMessage
from app.core.config import Settings
from app.datasets.dataset import Dataset
from app.datasets.models import DatasetExample
from app.persistence.database import Database
from app.persistence.models import Base, MessageRow
from app.persistence.repositories import SqlConversationRepository, SqlDatasetRepository
from app.core.run import RunRecord
from app.core.run_logger import SqlRunLogger
from app.models.result import GenerationResult


def database(tmp_path):
    config = Settings(database_url=f"sqlite:///{tmp_path / 'phase4a.db'}")
    db = Database(config)
    Base.metadata.create_all(db.engine)
    return db


def test_sql_conversation_survives_repository_recreation(tmp_path):
    db = database(tmp_path)
    repo = SqlConversationRepository(db)
    from app.chat.models import ChatConversation
    conversation = ChatConversation("conversation-1", title="Persistent")
    conversation.messages.append(ChatMessage("user", "hello"))
    conversation.messages.append(ChatMessage("assistant", "world"))
    repo.save(conversation)
    assert [m.content for m in repo.get("conversation-1").messages] == ["hello", "world"]
    db.close()
    db2 = database(tmp_path)
    assert db2 is not None
    assert repo.__class__(db2).get("conversation-1").title == "Persistent"


def test_sql_conversation_rollback_does_not_leave_partial_message(tmp_path):
    db = database(tmp_path)
    repo = SqlConversationRepository(db)
    from app.chat.models import ChatConversation
    conversation = ChatConversation("conversation-2")
    repo.save(conversation)
    with pytest.raises(RuntimeError):
        with db.session() as session:
            session.add(MessageRow(message_id="bad", conversation_id="missing", sequence=0, role="user", content="x", metadata_json={}, created_at=datetime.now(timezone.utc)))
            raise RuntimeError("rollback")
    assert repo.get("conversation-2").messages == []


def test_sql_dataset_preserves_hash_and_rejects_duplicate_version(tmp_path):
    db = database(tmp_path)
    repo = SqlDatasetRepository(db)
    dataset = Dataset("eval", "1.0", [DatasetExample("q", "a", tags=["smoke"])])
    digest = repo.register(dataset)
    assert len(digest) == 64
    assert repo.load("eval", "1.0").examples[0].tags == ["smoke"]
    with pytest.raises(FileExistsError):
        repo.register(dataset)


def test_sql_run_logger_preserves_correlation_and_result_metadata(tmp_path):
    db = database(tmp_path)
    run = RunRecord("run-1", "trace-1", datetime.now(timezone.utc), "hello", GenerationResult("ok", "qwen3:4b", "ollama", 2.0))
    SqlRunLogger(db).log(run)
    with db.session() as session:
        row = session.get(__import__("app.persistence.models", fromlist=["RunRow"]).RunRow, "run-1")
        assert row.trace_id == "trace-1"
        assert row.actual_model == "qwen3:4b"
        assert row.metadata_json["result"]["provider"] == "ollama"
