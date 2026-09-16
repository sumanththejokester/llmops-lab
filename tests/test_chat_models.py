from app.chat.models import (
    ChatConversation,
    ChatMessage,
    ChatResponse,
)


def test_chat_message_accepts_supported_roles():
    message = ChatMessage(
        role="user",
        content="Hello",
    )

    assert message.role == "user"
    assert message.content == "Hello"
    assert message.timestamp is not None


def test_chat_message_rejects_invalid_role():
    try:
        ChatMessage(
            role="invalid",
            content="Hello",
        )
        assert False
    except ValueError as exc:
        assert "Unsupported message role" in str(exc)


def test_chat_conversation_adds_messages():
    conversation = ChatConversation(
        conversation_id="test-123",
    )

    conversation.add_message("user", "Hello")
    conversation.add_message("assistant", "Hi!")

    assert conversation.message_count == 2
    assert conversation.messages[0].content == "Hello"
    assert conversation.messages[1].content == "Hi!"


def test_chat_conversation_history():
    conversation = ChatConversation(
        conversation_id="test-123",
    )

    conversation.add_message("user", "What is LLMOps?")
    conversation.add_message("assistant", "LLMOps is...")

    assert conversation.history() == [
        {
            "role": "user",
            "content": "What is LLMOps?",
        },
        {
            "role": "assistant",
            "content": "LLMOps is...",
        },
    ]


def test_chat_response_contains_generation_metadata():
    message = ChatMessage(
        role="assistant",
        content="Hello!",
    )

    response = ChatResponse(
        conversation_id="test-123",
        message=message,
        model="qwen3:4b",
        provider="ollama",
        run_id="run-123",
        trace_id="trace-123",
        routing_reason="Selected highest-priority available route.",
    )

    assert response.model == "qwen3:4b"
    assert response.provider == "ollama"
    assert response.run_id == "run-123"
    assert response.trace_id == "trace-123"
    assert response.routing_reason is not None
