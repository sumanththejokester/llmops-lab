import os
from uuid import uuid4

import pytest

from app.rag.models import DocumentChunk
from app.rag.vectorstore.models import VectorRecord
from app.rag.vectorstore.qdrant import QdrantVectorStore
from app.core.config import Settings
from app.persistence.database import Database
from app.rag.models import Document
from app.rag.vectorstore.document_repository import DocumentRepository
from app.rag.vectorstore.reconciliation import VectorReconciler


pytestmark = pytest.mark.integration


def test_qdrant_http_restart_persistence():
    url = os.getenv("LLMOPS_QDRANT_URL", "http://127.0.0.1:6333")
    collection = f"phase4b_{uuid4().hex}"
    store = QdrantVectorStore(url=url, collection_name=collection)
    document_id = f"persist-{uuid4()}"
    chunk = DocumentChunk(f"{document_id}-chunk-0", document_id, "persistent qdrant content", 0)
    store.add([VectorRecord(chunk.chunk_id, chunk, [1.0, 0.0], {"embedding_version": "v1"})])
    assert store.count_for_document(chunk.document_id) == 1
    restarted = QdrantVectorStore(url=url, collection_name=collection)
    restarted.set_scope(chunk.document_id)
    assert restarted.search([1.0, 0.0], exact=True)[0].record.chunk.content == "persistent qdrant content"


def test_postgres_qdrant_reconciliation():
    database_url = os.getenv("LLMOPS_DATABASE_URL")
    if not database_url or not database_url.startswith("postgresql"):
        pytest.skip("Set LLMOPS_DATABASE_URL to an isolated PostgreSQL database.")
    database = Database(Settings(database_url=database_url))
    collection = f"phase4b_reconcile_{uuid4().hex}"
    store = QdrantVectorStore(url=os.getenv("LLMOPS_QDRANT_URL", "http://127.0.0.1:6333"), collection_name=collection)
    repository = DocumentRepository(database)
    document_id = f"reconcile-{uuid4()}"
    document = Document(document_id, "reconcile.txt", "reconcile content", "text/plain")
    chunk = DocumentChunk(f"{document_id}-chunk-0", document_id, "reconcile content", 0)
    repository.upsert(document, [chunk], chunking_hash="v1", embedding_model="fake", embedding_version="v1", embedding_dimensions=2)
    store.add([VectorRecord(chunk.chunk_id, chunk, [1.0, 0.0], {})])
    assert VectorReconciler(repository, store).check(document_id).consistent
    database.close()
