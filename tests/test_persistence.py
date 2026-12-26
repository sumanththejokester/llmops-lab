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
from app.rag.models import Document, DocumentChunk
from app.rag.vectorstore.document_repository import DocumentRepository, sha256_text
from app.rag.vectorstore.in_memory import InMemoryVectorStore
from app.rag.vectorstore.persistent_indexer import PersistentDocumentIndexer
from app.rag.chunking.recursive import RecursiveChunkingStrategy
from app.rag.chunking.models import ChunkingConfig
from app.rag.embeddings.provider import EmbeddingProvider


class FakeEmbeddingProvider(EmbeddingProvider):
    model_name = "fake-embedding"
    dimensions = 2
    version = "v1"

    def __init__(self):
        self.calls = 0

    def embed(self, text):
        self.calls += 1
        return [1.0, 0.0]

    def embed_batch(self, texts):
        self.calls += len(texts)
        return [[1.0, 0.0] for _ in texts]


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


def test_sql_conversation_and_dataset_repositories_fail_closed_across_tenants(tmp_path):
    db = database(tmp_path)
    from app.chat.models import ChatConversation

    conversations = SqlConversationRepository(db)
    conversations.save(ChatConversation("tenant-a-chat", metadata={"tenant_id": "tenant-a"}), tenant_id="tenant-a")
    assert conversations.get("tenant-a-chat", tenant_id="tenant-a").conversation_id == "tenant-a-chat"
    with pytest.raises(KeyError):
        conversations.get("tenant-a-chat", tenant_id="tenant-b")
    assert conversations.list(tenant_id="tenant-b") == []

    datasets = SqlDatasetRepository(db)
    datasets.register(Dataset("tenant-eval", "1", [DatasetExample("a", "a")]), tenant_id="tenant-a")
    assert datasets.load("tenant-eval", "1", tenant_id="tenant-a").name == "tenant-eval"
    with pytest.raises(FileNotFoundError):
        datasets.load("tenant-eval", "1", tenant_id="tenant-b")
    assert datasets.list_names(tenant_id="tenant-b") == []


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


def test_document_manifest_preserves_chunk_metadata_and_is_replaceable(tmp_path):
    db = database(tmp_path)
    repo = DocumentRepository(db)
    document = Document("doc-1", "notes.txt", "alpha beta", "text/plain", {"source": "test"})
    chunks = [DocumentChunk("doc-1-chunk-0", "doc-1", "alpha", 0, 0, 5, {"page": 1})]
    repo.upsert(document, chunks, chunking_hash="chunk-v1", embedding_model="fake", embedding_version="v1", embedding_dimensions=2)
    manifest = repo.get("doc-1")
    assert manifest is not None
    assert manifest.content_sha256 == sha256_text("alpha beta")
    assert repo.get_chunks("doc-1")[0].metadata["page"] == 1
    repo.delete("doc-1")
    assert repo.get("doc-1") is None


def test_persistent_indexer_reuses_unchanged_embeddings(tmp_path):
    db = database(tmp_path)
    provider = FakeEmbeddingProvider()
    store = InMemoryVectorStore()
    indexer = PersistentDocumentIndexer(RecursiveChunkingStrategy(), ChunkingConfig(chunk_size=100, min_chunk_size=1), provider, store, DocumentRepository(db))
    document = Document("doc-reuse", "notes.txt", "unchanged content", "text/plain")
    assert indexer.index(document)["indexed"] == 1
    assert indexer.index(document) == {"indexed": 0, "reused": 1, "idempotent": True}
    assert provider.calls == 1
