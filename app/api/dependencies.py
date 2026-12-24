from __future__ import annotations

from dataclasses import dataclass, field
from threading import RLock

from fastapi import Request

from app.agent.factory import build_agent_runtime
from app.chat.service import ChatService
from app.models.catalog import ModelCatalog, build_model_catalog
from app.models.factory import build_model_gateway
from app.models.router_service import ModelRouter
from app.datasets.registry import DatasetRegistry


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

    def initialize(self) -> None:
        if self.router is None:
            self.router = ModelRouter(self.catalog.to_registry())
        if self.gateway is None:
            self.gateway = build_model_gateway(router=self.router)
        if self.agent_runtime is None:
            self.agent_runtime = build_agent_runtime(self.gateway)
        if self.chat is None:
            self.chat = ChatService(
                self.gateway,
                agent_runtime=self.agent_runtime,
            )
        if self.dataset_registry is None:
            self.dataset_registry = DatasetRegistry()

    def close(self) -> None:
        """Release future external resources; current adapters are synchronous."""

    def get_rag_chat(self):
        if self.rag_chat is None:
            from app.rag_chat.service import RAGChatService

            self.rag_chat = RAGChatService()
        return self.rag_chat

    def get_rag_service(self):
        if self.rag_service is None:
            from app.dashboard.rag_chat_ui import build_rag_service

            self.rag_service = build_rag_service()
        return self.rag_service


def get_container(request: Request):
    container = getattr(request.app.state, "container", None)
    if container is None:
        raise RuntimeError("Application dependencies are not initialized.")
    container.initialize()
    return container
