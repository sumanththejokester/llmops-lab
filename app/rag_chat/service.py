from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from app.core.config import settings
from app.rag.models import Document
from app.rag.generation.models import RAGGenerationConfig
from app.rag_chat.models import (
    RAGChatConversation,
    RAGChatMessage,
)
from app.rag.loaders.document_loader import DocumentLoader


class RAGChatService:
    """Persistent document-scoped RAG chat management."""

    def __init__(
        self,
        storage_dir: str | Path = "data/rag_chats",
        repository=None,
    ) -> None:
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)

        self.history_path = self.storage_dir / "history.json"
        self.repository = repository

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _load_all(self) -> list[RAGChatConversation]:
        if self.repository is not None:
            return self.repository.load_all()
        if not self.history_path.exists():
            return []

        try:
            data = json.loads(
                self.history_path.read_text(
                    encoding="utf-8"
                )
            )
        except (json.JSONDecodeError, OSError):
            return []

        return [
            RAGChatConversation.from_dict(item)
            for item in data.get("conversations", [])
        ]

    def _save_all(
        self,
        conversations: list[RAGChatConversation],
    ) -> None:
        if self.repository is not None:
            self.repository.save_all(conversations)
            return
        payload = {
            "conversations": [
                conversation.to_dict()
                for conversation in conversations
            ]
        }

        temp_path = self.history_path.with_suffix(".tmp")

        temp_path.write_text(
            json.dumps(
                payload,
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        temp_path.replace(self.history_path)

    # ------------------------------------------------------------------
    # Conversation lifecycle
    # ------------------------------------------------------------------

    def create_conversation(
        self,
        title: str = "New RAG Chat",
        model: str = settings.default_model,
        provider: str = settings.default_provider,
        metadata: dict | None = None,
    ) -> RAGChatConversation:
        conversation = RAGChatConversation(
            title=title,
            model=model,
            provider=provider,
            metadata=dict(metadata or {}),
        )

        conversations = self._load_all()
        conversations.insert(0, conversation)
        self._save_all(conversations)

        self._create_conversation_directory(
            conversation.conversation_id
        )

        return conversation

    def get_conversation(
        self,
        conversation_id: str,
    ) -> RAGChatConversation | None:
        conversations = self._load_all()

        for conversation in conversations:
            if conversation.conversation_id == conversation_id:
                return conversation

        return None

    def list_conversations(
        self,
    ) -> list[RAGChatConversation]:
        conversations = self._load_all()

        return sorted(
            conversations,
            key=lambda conversation: conversation.updated_at,
            reverse=True,
        )

    def delete_conversation(
        self,
        conversation_id: str,
    ) -> bool:
        conversations = self._load_all()

        target = next(
            (
                conversation
                for conversation in conversations
                if conversation.conversation_id == conversation_id
            ),
            None,
        )

        if target is None:
            return False

        remaining = [
            conversation
            for conversation in conversations
            if conversation.conversation_id != conversation_id
        ]

        self._save_all(remaining)

        conversation_dir = (
            self.storage_dir / conversation_id
        )

        if conversation_dir.exists():
            shutil.rmtree(conversation_dir)

        return True

    def rename_conversation(
        self,
        conversation_id: str,
        title: str,
    ) -> RAGChatConversation:
        conversations = self._load_all()

        target = next(
            (
                conversation
                for conversation in conversations
                if conversation.conversation_id == conversation_id
            ),
            None,
        )

        if target is None:
            raise ValueError(
                f"Conversation not found: {conversation_id}"
            )

        target.rename(title)
        self._save_all(conversations)

        return target

    def update_generation_target(
        self,
        conversation_id: str,
        *,
        model: str,
        provider: str,
    ) -> RAGChatConversation:
        """Persist the provider/model used for future RAG answers."""
        if not model.strip() or not provider.strip():
            raise ValueError("model and provider must not be empty.")

        conversations = self._load_all()
        target = next(
            (
                conversation
                for conversation in conversations
                if conversation.conversation_id == conversation_id
            ),
            None,
        )

        if target is None:
            raise ValueError(
                f"Conversation not found: {conversation_id}"
            )

        target.model = model
        target.provider = provider
        target.updated_at = datetime.now(timezone.utc)
        self._save_all(conversations)
        return target

    # ------------------------------------------------------------------
    # Messages
    # ------------------------------------------------------------------

    def add_message(
        self,
        conversation_id: str,
        message: RAGChatMessage,
    ) -> RAGChatConversation:
        conversations = self._load_all()

        target = next(
            (
                conversation
                for conversation in conversations
                if conversation.conversation_id == conversation_id
            ),
            None,
        )

        if target is None:
            raise ValueError(
                f"Conversation not found: {conversation_id}"
            )

        target.add_message(message)

        self._save_all(conversations)

        return target

    # ------------------------------------------------------------------
    # Documents
    # ------------------------------------------------------------------

    # def save_document(
    #     self,
    #     conversation_id: str,
    #     source_path: str | Path,
    #     filename: str,
    # ) -> Path:
    #     conversation = self.get_conversation(
    #         conversation_id
    #     )

    #     if conversation is None:
    #         raise ValueError(
    #             f"Conversation not found: {conversation_id}"
    #         )

    #     source_path = Path(source_path)

    #     if not source_path.exists():
    #         raise FileNotFoundError(
    #             f"Document not found: {source_path}"
    #         )

    #     conversation_dir = (
    #         self.storage_dir
    #         / conversation_id
    #         / "documents"
    #     )

    #     conversation_dir.mkdir(
    #         parents=True,
    #         exist_ok=True,
    #     )

    #     destination = conversation_dir / filename

    #     shutil.copy2(
    #         source_path,
    #         destination,
    #     )

    #     conversation.set_document(
    #         document_id=conversation.document_id or "",
    #         filename=filename,
    #         path=str(destination),
    #     )

    #     # We intentionally update the document ID separately later
    #     # because the actual Document object is created by DocumentLoader.
    #     conversations = self._load_all()

    #     for index, item in enumerate(conversations):
    #         if item.conversation_id == conversation_id:
    #             conversations[index] = conversation
    #             break

    #     self._save_all(conversations)

    #     return destination
    
    def get_conversation_history(
        self,
        conversation_id: str,
    ) -> list[RAGChatMessage]:
        """Return messages for a conversation."""

        conversation = self.get_conversation(conversation_id)

        if conversation is None:
            raise ValueError(
                f"Conversation not found: {conversation_id}"
            )

        return list(conversation.messages)
    
    def ask(
        self,
        conversation_id: str,
        query: str,
        rag_service,
    ) :
        """Ask a question within a persistent document-scoped conversation."""

        if not isinstance(query, str):
            raise TypeError("query must be a string")

        query = query.strip()

        if not query:
            raise ValueError("query cannot be empty")

        conversation = self.get_conversation(conversation_id)

        if conversation is None:
            raise ValueError(
                f"Conversation not found: {conversation_id}"
            )

        if not conversation.document_path:
            raise ValueError(
                "Conversation does not have an attached document."
            )

        document_path = Path(conversation.document_path)

        if not document_path.exists():
            raise FileNotFoundError(
                f"Document not found: {document_path}"
            )

        # Load the persisted document.
        loader = DocumentLoader()

        document = loader.load(
            document_path,
            source_name=conversation.document_filename,
        )
        
        document.document_id = conversation.document_id

        # Prepare/index only when this document changes.
        rag_service.prepare_document(document)

        # Get previous conversation messages.
        messages = self.get_conversation_history(
            conversation_id
        )

        conversation_history = [
            {
                "role": message.role,
                "content": message.content,
            }
            for message in messages
        ]

        # Generate the answer using both document context
        # and previous conversation history.
        base_generation = getattr(
            getattr(rag_service, "config", None),
            "generation",
            RAGGenerationConfig(),
        )

        result = rag_service.ask(
            document=document,
            query=query,
            conversation_history=conversation_history,
            generation_config=RAGGenerationConfig(
                provider=conversation.provider,
                model=conversation.model,
                temperature=base_generation.temperature,
                max_tokens=base_generation.max_tokens,
                think=base_generation.think,
            ),
        )

        # Persist the user's question.
        self.add_message(
            conversation_id,
            RAGChatMessage(
                role="user",
                content=query,
            ),
        )

        # Persist the assistant's answer and citations.
        citations = []

        for citation in getattr(result, "citations", []) or []:
            if hasattr(citation, "to_dict"):
                citations.append(citation.to_dict())
            elif isinstance(citation, dict):
                citations.append(citation)

        self.add_message(
            conversation_id,
            RAGChatMessage(
                role="assistant",
                content=result.answer,
                citations=citations,
                metadata=getattr(result, "metadata", {}) or {},
            ),
        )

        return result
    
    def save_uploaded_document(
        self,
        conversation_id: str,
        filename: str,
        content: bytes,
    ) -> Path:
        """Persist an uploaded document for a conversation."""

        if not filename:
            raise ValueError("filename cannot be empty.")

        if not isinstance(content, bytes):
            raise TypeError("content must be bytes.")

        conversation = self.get_conversation(conversation_id)

        if conversation is None:
            raise ValueError(
                f"Conversation not found: {conversation_id}"
            )

        documents_dir = (
            self.storage_dir
            / conversation_id
            / "documents"
        )

        documents_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        destination = documents_dir / Path(filename).name

        destination.write_bytes(content)

        return destination

    def attach_document(
        self,
        conversation_id: str,
        document: Document,
        document_path: str | Path,
    ) -> RAGChatConversation:
        if not isinstance(document, Document):
            raise TypeError(
                "document must be a Document."
            )

        conversations = self._load_all()

        target = next(
            (
                conversation
                for conversation in conversations
                if conversation.conversation_id == conversation_id
            ),
            None,
        )

        if target is None:
            raise ValueError(
                f"Conversation not found: {conversation_id}"
            )

        target.set_document(
            document_id=document.document_id,
            filename=document.filename,
            path=str(document_path),
        )

        self._save_all(conversations)

        return target

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------

    def search(
        self,
        query: str,
    ) -> list[RAGChatConversation]:
        query = query.strip().lower()

        if not query:
            return self.list_conversations()

        return [
            conversation
            for conversation in self.list_conversations()
            if (
                query in conversation.title.lower()
                or any(
                    query in message.content.lower()
                    for message in conversation.messages
                )
                or (
                    conversation.document_filename
                    and query
                    in conversation.document_filename.lower()
                )
            )
        ]

    # ------------------------------------------------------------------
    # Internal filesystem helpers
    # ------------------------------------------------------------------

    def _create_conversation_directory(
        self,
        conversation_id: str,
    ) -> Path:
        directory = (
            self.storage_dir / conversation_id
        )

        (directory / "documents").mkdir(
            parents=True,
            exist_ok=True,
        )

        return directory
