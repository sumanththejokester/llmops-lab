from pathlib import Path

import pytest

from app.rag.models import Document
from app.rag_chat.models import RAGChatMessage
from app.rag_chat.service import RAGChatService
from app.rag.loaders.document_loader import DocumentLoader

def test_create_and_load_conversation(tmp_path: Path):
    service = RAGChatService(tmp_path / "rag_chats")

    conversation = service.create_conversation(
        title="Invoice Questions"
    )

    loaded = service.get_conversation(
        conversation.conversation_id
    )

    assert loaded is not None
    assert loaded.title == "Invoice Questions"
    assert loaded.model == "qwen3:4b"


def test_add_messages_persists(tmp_path: Path):
    service = RAGChatService(tmp_path / "rag_chats")

    conversation = service.create_conversation()

    service.add_message(
        conversation.conversation_id,
        RAGChatMessage(
            role="user",
            content="What is the total?",
        ),
    )

    service.add_message(
        conversation.conversation_id,
        RAGChatMessage(
            role="assistant",
            content="The total is ₹2,899.50.",
        ),
    )

    loaded = service.get_conversation(
        conversation.conversation_id
    )

    assert loaded is not None
    assert len(loaded.messages) == 2
    assert loaded.messages[0].content == "What is the total?"
    assert loaded.messages[1].content == (
        "The total is ₹2,899.50."
    )

def ask(
    self,
    conversation_id: str,
    query: str,
    rag_service,
):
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

    # Generate the answer using document context
    # and previous conversation history.
    result = rag_service.ask(
        document=document,
        query=query,
        conversation_history=conversation_history,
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

def test_rename_conversation(tmp_path: Path):
    service = RAGChatService(tmp_path / "rag_chats")

    conversation = service.create_conversation()

    service.rename_conversation(
        conversation.conversation_id,
        "Invoice Analysis",
    )

    loaded = service.get_conversation(
        conversation.conversation_id
    )

    assert loaded is not None
    assert loaded.title == "Invoice Analysis"


def test_delete_conversation(tmp_path: Path):
    service = RAGChatService(tmp_path / "rag_chats")

    conversation = service.create_conversation()

    assert service.delete_conversation(
        conversation.conversation_id
    )

    assert service.get_conversation(
        conversation.conversation_id
    ) is None


def test_attach_document(tmp_path: Path):
    service = RAGChatService(tmp_path / "rag_chats")

    conversation = service.create_conversation()

    document = Document(
        document_id="doc-123",
        filename="invoice.pdf",
        content="Grand total: 2899.50",
        content_type="application/pdf",
    )

    document_path = (
        tmp_path
        / "rag_chats"
        / conversation.conversation_id
        / "documents"
        / "invoice.pdf"
    )

    document_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    document_path.write_text(
        "test",
        encoding="utf-8",
    )

    service.attach_document(
        conversation.conversation_id,
        document,
        document_path,
    )

    loaded = service.get_conversation(
        conversation.conversation_id
    )

    assert loaded is not None
    assert loaded.document_id == "doc-123"
    assert loaded.document_filename == "invoice.pdf"
    assert loaded.document_path == str(document_path)


def test_search_conversations(tmp_path: Path):
    service = RAGChatService(tmp_path / "rag_chats")

    first = service.create_conversation(
        title="Invoice Questions"
    )

    second = service.create_conversation(
        title="Research Paper"
    )

    service.add_message(
        second.conversation_id,
        RAGChatMessage(
            role="user",
            content="What methodology was used?",
        ),
    )

    results = service.search("invoice")

    assert len(results) == 1
    assert results[0].conversation_id == first.conversation_id

    results = service.search("methodology")

    assert len(results) == 1
    assert results[0].conversation_id == second.conversation_id
    
def test_save_uploaded_document(tmp_path: Path):
    service = RAGChatService(tmp_path / "rag_chats")

    conversation = service.create_conversation()

    content = b"Grand total: 2899.50"

    document_path = service.save_uploaded_document(
        conversation.conversation_id,
        "invoice.pdf",
        content,
    )

    assert document_path.exists()
    assert document_path.read_bytes() == content
    assert document_path.name == "invoice.pdf"
    assert (
        document_path.parent.name
        == "documents"
    )
    
def test_ask_uses_history_and_persists_messages(tmp_path: Path):
    service = RAGChatService(tmp_path / "rag_chats")

    conversation = service.create_conversation(
        title="Invoice Questions"
    )

    document_path = service.save_uploaded_document(
        conversation.conversation_id,
        "invoice.txt",
        b"Grand total: 2899.50",
    )

    document = Document(
        document_id="doc-123",
        filename="invoice.txt",
        content="Grand total: 2899.50",
        content_type="text/plain",
    )

    service.attach_document(
        conversation.conversation_id,
        document,
        document_path,
    )

    service.add_message(
        conversation.conversation_id,
        RAGChatMessage(
            role="user",
            content="What is the grand total?",
        ),
    )

    service.add_message(
        conversation.conversation_id,
        RAGChatMessage(
            role="assistant",
            content="The grand total is ₹2,899.50.",
        ),
    )

    class FakeResult:
        answer = "Yes, that is the grand total."
        citations = []
        metadata = {}

    class FakeRAGService:
        def __init__(self):
            self.prepared_documents = []
            self.calls = []

        def prepare_document(self, document):
            self.prepared_documents.append(document)

        def ask(
            self,
            document,
            query,
            conversation_history=None,
            generation_config=None,
        ):
            self.calls.append(
                {
                    "document": document,
                    "query": query,
                    "conversation_history": conversation_history,
                    "generation_config": generation_config,
                }
            )
            return FakeResult()

    rag_service = FakeRAGService()

    result = service.ask(
        conversation_id=conversation.conversation_id,
        query="Is that the total amount?",
        rag_service=rag_service,
    )

    assert result.answer == "Yes, that is the grand total."

    assert len(rag_service.prepared_documents) == 1

    assert len(rag_service.calls) == 1

    call = rag_service.calls[0]

    assert call["query"] == "Is that the total amount?"

    assert call["document"].filename == "invoice.txt"

    assert call["conversation_history"] == [
        {
            "role": "user",
            "content": "What is the grand total?",
        },
        {
            "role": "assistant",
            "content": "The grand total is ₹2,899.50.",
        },
    ]

    loaded = service.get_conversation(
        conversation.conversation_id
    )

    assert loaded is not None

    assert len(loaded.messages) == 4

    assert loaded.messages[2].role == "user"
    assert loaded.messages[2].content == (
        "Is that the total amount?"
    )

    assert loaded.messages[3].role == "assistant"
    assert loaded.messages[3].content == (
        "Yes, that is the grand total."
    )
def test_update_generation_target_persists_provider_and_model(tmp_path: Path):
    service = RAGChatService(tmp_path / "rag_chats")
    conversation = service.create_conversation()

    service.update_generation_target(
        conversation.conversation_id,
        provider="groq",
        model="openai/gpt-oss-20b",
    )

    loaded = service.get_conversation(conversation.conversation_id)
    assert loaded is not None
    assert loaded.provider == "groq"
    assert loaded.model == "openai/gpt-oss-20b"
