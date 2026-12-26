from __future__ import annotations

from datetime import datetime, timezone
from typing import Protocol
from uuid import uuid4

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from app.chat.models import ChatConversation, ChatMessage
from app.rag_chat.models import RAGChatConversation, RAGChatMessage
from app.datasets.dataset import Dataset
from app.datasets.models import DatasetExample
from app.datasets.serialization import dataset_hash
from app.persistence.database import Database
from app.persistence.models import ConversationRow, DatasetCaseRow, DatasetRow, MessageRow, RagConversationRow, RagMessageRow


class ConversationRepository(Protocol):
    def save(self, conversation: ChatConversation) -> None: ...
    def get(self, conversation_id: str) -> ChatConversation: ...
    def list(self) -> list[ChatConversation]: ...
    def delete(self, conversation_id: str) -> None: ...


class InMemoryConversationRepository:
    def __init__(self): self.items: dict[str, ChatConversation] = {}
    def save(self, conversation): self.items[conversation.conversation_id] = conversation
    def get(self, conversation_id): return self.items[conversation_id]
    def list(self): return list(self.items.values())
    def delete(self, conversation_id): del self.items[conversation_id]


class SqlConversationRepository:
    def __init__(self, database: Database): self.database = database
    @staticmethod
    def _domain(row):
        return ChatConversation(row.conversation_id, [ChatMessage(m.role, m.content, m.created_at, m.metadata_json) for m in row.messages], row.model, row.provider, row.use_auto_routing, row.title, row.metadata_json)
    @staticmethod
    def _owned(row, tenant_id):
        return tenant_id is None or (row.metadata_json or {}).get("tenant_id") == tenant_id

    def save(self, conversation, *, tenant_id=None):
        with self.database.session() as s:
            row = s.get(ConversationRow, conversation.conversation_id, with_for_update=True)
            now = datetime.now(timezone.utc)
            if row is not None and not self._owned(row, tenant_id):
                raise KeyError(f"Conversation not found: {conversation.conversation_id}")
            if row is None:
                row = ConversationRow(conversation_id=conversation.conversation_id, created_at=now, updated_at=now)
                s.add(row)
            row.title, row.model, row.provider = conversation.title or "New Chat", conversation.model, conversation.provider
            metadata = dict(conversation.metadata or {})
            if tenant_id is not None:
                metadata["tenant_id"] = tenant_id
            row.use_auto_routing, row.metadata_json, row.updated_at = conversation.use_auto_routing, metadata, now
            s.execute(delete(MessageRow).where(MessageRow.conversation_id == row.conversation_id))
            s.flush()
            for sequence, message in enumerate(conversation.messages):
                s.add(MessageRow(message_id=str(uuid4()), conversation_id=row.conversation_id, sequence=sequence, role=message.role, content=message.content, metadata_json=message.metadata, created_at=message.timestamp))
    def get(self, conversation_id, *, tenant_id=None):
        with self.database.session() as s:
            row = s.get(ConversationRow, conversation_id)
            if row is None or not self._owned(row, tenant_id): raise KeyError(f"Conversation not found: {conversation_id}")
            return self._domain(row)
    def list(self, *, tenant_id=None):
        with self.database.session() as s:
            rows = s.scalars(select(ConversationRow).order_by(ConversationRow.updated_at.desc())).all()
            return [self._domain(r) for r in rows if self._owned(r, tenant_id)]
    def delete(self, conversation_id, *, tenant_id=None):
        with self.database.session() as s:
            row = s.get(ConversationRow, conversation_id)
            if row is None or not self._owned(row, tenant_id): raise KeyError(f"Conversation not found: {conversation_id}")
            s.delete(row)


class SqlDatasetRepository:
    def __init__(self, database: Database): self.database = database
    @staticmethod
    def _owned(row, tenant_id):
        return tenant_id is None or (row.metadata_json or {}).get("tenant_id") == tenant_id

    def register(self, dataset: Dataset, *, tenant_id=None) -> str:
        digest = dataset_hash(dataset)
        try:
            with self.database.session() as s:
                if s.scalar(select(DatasetRow).where(DatasetRow.name == dataset.name, DatasetRow.version == dataset.version)):
                    raise FileExistsError(f"Dataset version already exists: {dataset.name}/{dataset.version}")
                metadata = dict(dataset.metadata or {})
                if tenant_id is not None:
                    metadata["tenant_id"] = tenant_id
                row = DatasetRow(name=dataset.name, version=dataset.version, sha256=digest, description=dataset.description, metadata_json=metadata)
                row.examples = [DatasetCaseRow(sequence=i, input=e.input, expected_output=e.expected_output, metadata_json=e.metadata, tags=e.tags) for i, e in enumerate(dataset.examples)]
                s.add(row)
        except IntegrityError as exc:
            raise FileExistsError(f"Dataset version already exists: {dataset.name}/{dataset.version}") from exc
        return digest
    def load(self, name, version, *, tenant_id=None):
        with self.database.session() as s:
            row = s.scalar(select(DatasetRow).where(DatasetRow.name == name, DatasetRow.version == version))
            if row is None or not self._owned(row, tenant_id): raise FileNotFoundError(f"Dataset '{name}' version '{version}' was not found")
            return Dataset(name=row.name, version=row.version, description=row.description, metadata=row.metadata_json, examples=[DatasetExample(e.input, e.expected_output, e.metadata_json, e.tags) for e in row.examples])
    def list_names(self, *, tenant_id=None):
        with self.database.session() as s:
            rows = s.scalars(select(DatasetRow).order_by(DatasetRow.name)).all()
            return sorted({r.name for r in rows if self._owned(r, tenant_id)})
    def list_versions(self, name, *, tenant_id=None):
        with self.database.session() as s:
            rows = s.scalars(select(DatasetRow).where(DatasetRow.name == name).order_by(DatasetRow.version)).all()
            return [r.version for r in rows if self._owned(r, tenant_id)]


class SqlRAGConversationRepository:
    """Relational metadata/history adapter; document bytes remain local files."""
    def __init__(self, database: Database): self.database = database
    @staticmethod
    def _domain(row):
        return RAGChatConversation(conversation_id=row.conversation_id, title=row.title, document_id=row.document_id, document_filename=row.document_filename, document_path=row.document_path, provider=row.provider, model=row.model, messages=[RAGChatMessage(role=m.role, content=m.content, citations=m.citations, metadata=m.metadata_json, created_at=m.created_at) for m in row.messages], created_at=row.created_at, updated_at=row.updated_at, metadata=row.metadata_json)
    @staticmethod
    def _owned(row, tenant_id):
        return tenant_id is None or (row.metadata_json or {}).get("tenant_id") == tenant_id

    def load_all(self, *, tenant_id=None):
        with self.database.session() as s:
            rows = s.scalars(select(RagConversationRow).order_by(RagConversationRow.updated_at.desc())).all()
            return [self._domain(r) for r in rows if self._owned(r, tenant_id)]
    def save_all(self, conversations, *, tenant_id=None):
        with self.database.session() as s:
            existing = {r.conversation_id: r for r in s.scalars(select(RagConversationRow).with_for_update()) if self._owned(r, tenant_id)}
            wanted = {c.conversation_id for c in conversations}
            for key, row in existing.items():
                if key not in wanted: s.delete(row)
            for conversation in conversations:
                row = existing.get(conversation.conversation_id)
                if row is None:
                    row = RagConversationRow(conversation_id=conversation.conversation_id, created_at=conversation.created_at)
                    s.add(row)
                row.title, row.document_id, row.document_filename, row.document_path = conversation.title, conversation.document_id, conversation.document_filename, conversation.document_path
                metadata = dict(conversation.metadata or {})
                if tenant_id is not None:
                    metadata["tenant_id"] = tenant_id
                row.provider, row.model, row.metadata_json, row.updated_at = conversation.provider, conversation.model, metadata, conversation.updated_at
                s.execute(delete(RagMessageRow).where(RagMessageRow.conversation_id == row.conversation_id))
                s.flush()
                for sequence, message in enumerate(conversation.messages):
                    s.add(RagMessageRow(message_id=str(uuid4()), conversation_id=row.conversation_id, sequence=sequence, role=message.role, content=message.content, citations=message.citations, metadata_json=message.metadata, created_at=message.created_at))
