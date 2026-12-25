from __future__ import annotations

from dataclasses import dataclass, field
from threading import RLock

from fastapi import Request

from app.agent.factory import build_agent_runtime
from app.chat.service import ChatService
from app.models.catalog import ModelCatalog, build_model_catalog
from app.models.discovery import OllamaDiscovery
from app.models.factory import build_model_gateway
from app.models.router_service import ModelRouter
from app.datasets.registry import DatasetRegistry
from app.core.config import settings
from app.persistence.database import Database
from app.persistence.models import Base
from app.persistence.repositories import SqlConversationRepository, SqlDatasetRepository, SqlRAGConversationRepository
from app.rag.vectorstore.document_repository import DocumentRepository
from app.core.run_logger import SqlRunLogger
from app.core.coordination import CoordinationBackend, build_coordination_backend
from app.persistence.models import WorkerRow
from datetime import datetime, timedelta, timezone
from sqlalchemy import select


@dataclass
class ApplicationContainer:
    """Process-local application dependencies."""

    catalog: ModelCatalog = field(default_factory=build_model_catalog)
    gateway: object | None = None
    router: ModelRouter | None = None
    chat: ChatService | None = None
    agent_runtime: object | None = None
    rag_chat: object | None = None
    rag_service: object | None = None
    dataset_registry: DatasetRegistry | None = None
    conversation_lock: RLock = field(default_factory=RLock)
    database: Database | None = None
    coordination: CoordinationBackend | None = None
    ollama_discovery: OllamaDiscovery | None = None

    def initialize(self) -> None:
        if settings.persistence_backend not in {"file", "postgresql"}:
            raise ValueError("LLMOPS_PERSISTENCE_BACKEND must be 'file' or 'postgresql'.")
        if settings.job_backend not in {"local", "postgresql"}:
            raise ValueError("LLMOPS_JOB_BACKEND must be 'local' or 'postgresql'.")
        if (settings.persistence_backend == "postgresql" or settings.job_backend == "postgresql") and self.database is None:
            self.database = Database(settings)
        if self.coordination is None:
            self.coordination = build_coordination_backend(settings)
        if self.router is None:
            self.router = ModelRouter(self.catalog.to_registry())
        if self.gateway is None:
            self.gateway = build_model_gateway(
                router=self.router,
                run_logger=(SqlRunLogger(self.database) if self.database is not None else None),
                coordination=self.coordination,
            )
        if self.agent_runtime is None:
            self.agent_runtime = build_agent_runtime(self.gateway)
        if self.chat is None:
            self.chat = ChatService(
                self.gateway,
                agent_runtime=self.agent_runtime,
                conversation_repository=(
                    SqlConversationRepository(self.database)
                    if self.database is not None else None
                ),
            )
        if self.dataset_registry is None:
            self.dataset_registry = DatasetRegistry(
                repository=(SqlDatasetRepository(self.database) if self.database is not None else None)
            )

    def refresh_model_catalog(self):
        """Refresh local discovery while preserving configured policy routes."""
        if self.ollama_discovery is None:
            self.ollama_discovery = OllamaDiscovery(settings.ollama_host)
        self.catalog = build_model_catalog(
            discovery=self.ollama_discovery, refresh_discovery=True
        )
        self.router = ModelRouter(self.catalog.to_registry())
        return self.catalog

    def close(self) -> None:
        if self.database is not None:
            self.database.close()

    def storage_ready(self) -> bool:
        return self.database.check() if self.database is not None else True

    def vector_ready(self) -> bool:
        if settings.vector_backend != "qdrant":
            return True
        from qdrant_client import QdrantClient
        try:
            QdrantClient(url=settings.qdrant_url, timeout=settings.qdrant_timeout).get_collections()
            return True
        except Exception:
            return False

    def coordination_ready(self) -> bool:
        return self.coordination is not None and self.coordination.health()

    def worker_ready(self) -> bool:
        if settings.job_backend == "local":
            return True
        if self.database is None:
            return False
        cutoff = datetime.now(timezone.utc) - timedelta(seconds=max(settings.job_heartbeat_seconds * 3, 15))
        try:
            with self.database.session() as session:
                return session.execute(select(WorkerRow.worker_id).where(WorkerRow.status == "running", WorkerRow.heartbeat_at >= cutoff).limit(1)).scalar_one_or_none() is not None
        except Exception:
            return False

    def get_rag_chat(self):
        if self.rag_chat is None:
            from app.rag_chat.service import RAGChatService

            self.rag_chat = RAGChatService(
                repository=(SqlRAGConversationRepository(self.database) if self.database is not None else None)
            )
        return self.rag_chat

    def get_rag_service(self):
        if self.rag_service is None:
            from app.dashboard.rag_chat_ui import build_rag_service

            self.rag_service = build_rag_service(
                document_repository=(DocumentRepository(self.database) if self.database is not None else None),
                coordination_backend=self.coordination,
            )
        return self.rag_service


def get_container(request: Request):
    container = getattr(request.app.state, "container", None)
    if container is None:
        raise RuntimeError("Application dependencies are not initialized.")
    container.initialize()
    return container
