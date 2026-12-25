import pytest

from app.chat.models import ChatConversation
from app.chat.service import ChatService
from app.models.gateway import GatewayResult, RoutedGatewayResult
from app.models.router import RoutingDecision


class FakeGeneration:
    def __init__(
        self,
        text,
        model="qwen3:4b",
        provider="ollama",
    ):
        self.text = text
        self.model = model
        self.provider = provider
        self.latency_ms = 1.0
        self.prompt_tokens = 10
        self.completion_tokens = 5
        self.tokens_per_second = 5.0


class FakeGateway:
    def __init__(self):
        self.generate_calls = []
        self.routed_calls = []

    def generate_with_context(
        self,
        prompt,
        model=None,
        provider=None,
        **kwargs,
    ):
        self.generate_calls.append(
            {
                "prompt": prompt,
                "model": model,
                "provider": provider,
                "kwargs": kwargs,
            }
        )

        return GatewayResult(
            generation=FakeGeneration(
                text="Hello from Qwen.",
                model=model or "qwen3:4b",
                provider=provider or "ollama",
            ),
            run_id="run-1",
            trace_id="trace-1",
        )

    def generate_routed(
        self,
        prompt,
        routing_request=None,
        **kwargs,
    ):
        self.routed_calls.append(
            {
                "prompt": prompt,
                "routing_request": routing_request,
                "kwargs": kwargs,
            }
        )

        return RoutedGatewayResult(
            generation=FakeGeneration(
                text="Hello from routed model.",
                model="qwen3:4b",
                provider="ollama",
            ),
            run_id="run-routed",
            trace_id="trace-routed",
            routing_decision=RoutingDecision(
                model="qwen3:4b",
                provider="ollama",
                reason="Selected highest-priority available route.",
                metadata={
                    "policy": "PreferredModelRoutingPolicy",
                },
            ),
        )


def test_create_conversation():
    gateway = FakeGateway()
    service = ChatService(gateway)

    conversation = service.create_conversation(
        model="qwen3:4b",
        provider="ollama",
    )

    assert conversation.conversation_id
    assert conversation.model == "qwen3:4b"
    assert conversation.provider == "ollama"
    assert conversation.use_auto_routing is False


def test_create_auto_conversation():
    gateway = FakeGateway()
    service = ChatService(gateway)

    conversation = service.create_conversation(
        use_auto_routing=True,
    )

    assert conversation.conversation_id
    assert conversation.model is None
    assert conversation.provider is None
    assert conversation.use_auto_routing is True


def test_send_message_uses_selected_model():
    gateway = FakeGateway()
    service = ChatService(gateway)

    conversation = service.create_conversation(
        model="qwen3:4b",
        provider="ollama",
    )

    response = service.send_message(
        conversation.conversation_id,
        "Hello",
        temperature=0.0,
    )

    assert response.message.content == "Hello from Qwen."
    assert response.model == "qwen3:4b"
    assert response.provider == "ollama"
    assert response.run_id == "run-1"
    assert response.trace_id == "trace-1"

    assert len(gateway.generate_calls) == 1
    assert len(gateway.routed_calls) == 0

    call = gateway.generate_calls[0]

    assert call["model"] == "qwen3:4b"
    assert call["provider"] == "ollama"
    assert call["kwargs"]["temperature"] == 0.0
    assert "USER: Hello" in call["prompt"]
    assert call["prompt"].endswith("ASSISTANT:")


def test_send_message_uses_auto_routing():
    gateway = FakeGateway()
    service = ChatService(gateway)

    conversation = service.create_conversation(
        use_auto_routing=True,
    )

    response = service.send_message(
        conversation.conversation_id,
        "Which model should answer?",
    )

    assert response.message.content == "Hello from routed model."
    assert response.model == "qwen3:4b"
    assert response.provider == "ollama"
    assert response.routing_reason == (
        "Selected highest-priority available route."
    )

    assert len(gateway.generate_calls) == 0
    assert len(gateway.routed_calls) == 1


def test_conversation_history_is_sent_to_model():
    gateway = FakeGateway()
    service = ChatService(gateway)

    conversation = service.create_conversation(
        model="qwen3:4b",
        provider="ollama",
    )

    service.send_message(
        conversation.conversation_id,
        "My name is Alex.",
    )

    service.send_message(
        conversation.conversation_id,
        "What is my name?",
    )

    assert len(gateway.generate_calls) == 2

    second_prompt = gateway.generate_calls[1]["prompt"]

    assert "USER: My name is Alex." in second_prompt
    assert "ASSISTANT: Hello from Qwen." in second_prompt
    assert "USER: What is my name?" in second_prompt
    assert second_prompt.endswith("ASSISTANT:")


def test_send_message_can_change_model():
    gateway = FakeGateway()
    service = ChatService(gateway)

    conversation = service.create_conversation(
        model="qwen3:4b",
        provider="ollama",
    )

    response = service.send_message(
        conversation.conversation_id,
        "Use another model.",
        model="llama3.2:3b",
        provider="ollama",
    )

    assert response.model == "llama3.2:3b"
    assert conversation.model == "llama3.2:3b"
    assert conversation.use_auto_routing is False


def test_send_message_rejects_empty_content():
    gateway = FakeGateway()
    service = ChatService(gateway)

    conversation = service.create_conversation(
        model="qwen3:4b",
        provider="ollama",
    )

    try:
        service.send_message(
            conversation.conversation_id,
            "",
        )
        assert False
    except ValueError as exc:
        assert "content" in str(exc)


def test_unknown_conversation_is_rejected():
    gateway = FakeGateway()
    service = ChatService(gateway)

    try:
        service.send_message(
            "does-not-exist",
            "Hello",
        )
        assert False
    except KeyError as exc:
        assert "Conversation not found" in str(exc)


def test_delete_conversation():
    gateway = FakeGateway()
    service = ChatService(gateway)

    conversation = service.create_conversation(
        model="qwen3:4b",
    )

    service.delete_conversation(
        conversation.conversation_id,
    )

    assert service.list_conversations() == []


def test_restore_conversation_uses_repository_api():
    gateway = FakeGateway()
    service = ChatService(gateway)
    conversation = ChatConversation(
        conversation_id="restored-chat",
        title="Restored",
        model="qwen3:4b",
        provider="ollama",
    )

    service.restore_conversation(conversation)

    assert service.get_conversation("restored-chat") is conversation


def test_auto_routing_can_be_enabled_for_existing_conversation():
    gateway = FakeGateway()
    service = ChatService(gateway)

    conversation = service.create_conversation(
        model="qwen3:4b",
        provider="ollama",
    )

    service.send_message(
        conversation.conversation_id,
        "Use Auto.",
        use_auto_routing=True,
    )

    assert conversation.use_auto_routing is True
    assert conversation.model is None
    assert conversation.provider is None

def test_agent_runtime_can_be_injected():
    gateway = FakeGateway()

    class FakeAgentRuntime:
        def run(self, user_input, **kwargs):
            return type(
                "AgentResult",
                (),
                {
                    "success": True,
                    "output": "agent response",
                    "model": "qwen3:4b",
                    "provider": "ollama",
                    "run_id": "agent-run-1",
                    "trace_id": "agent-trace-1",
                },
            )()

    agent_runtime = FakeAgentRuntime()
    service = ChatService(
        gateway,
        agent_runtime=agent_runtime,
    )

    conversation = service.create_conversation(
        model="qwen3:4b",
        provider="ollama",
    )

    assert service.agent_runtime is agent_runtime
    assert conversation.conversation_id
    
def test_send_message_can_use_agent_runtime():
    gateway = FakeGateway()

    class FakeAgentRuntime:
        def __init__(self):
            self.calls = []

        def run(self, user_input, **kwargs):
            self.calls.append((user_input, kwargs))
            return type(
                "AgentResult",
                (),
                {
                    "success": True,
                    "output": "agent response",
                    "model": "qwen3:4b",
                    "provider": "ollama",
                    "run_id": "agent-run-1",
                    "trace_id": "agent-trace-1",
                },
            )()

    agent_runtime = FakeAgentRuntime()
    service = ChatService(
        gateway,
        agent_runtime=agent_runtime,
    )

    conversation = service.create_conversation(
        model="qwen3:4b",
        provider="ollama",
    )

    response = service.send_message(
        conversation.conversation_id,
        "Calculate 125 * 8.",
        use_agent=True,
    )

    assert response.message.content == "agent response"
    assert len(agent_runtime.calls) == 1
    assert agent_runtime.calls[0][0] == "Calculate 125 * 8."


def test_agent_response_preserves_model_provider_for_auto_conversation():
    gateway = FakeGateway()

    class FakeAgentRuntime:
        def run(self, user_input, **kwargs):
            return type(
                "AgentResult",
                (),
                {
                    "success": True,
                    "output": "10",
                    "model": "qwen3:4b",
                    "provider": "ollama",
                    "run_id": "agent-run-1",
                    "trace_id": "agent-trace-1",
                },
            )()

    service = ChatService(
        gateway,
        agent_runtime=FakeAgentRuntime(),
    )
    conversation = service.create_conversation(use_auto_routing=True)

    response = service.send_message(
        conversation.conversation_id,
        "Calculate 125 * 8.",
        use_agent=True,
    )

    assert response.model == "qwen3:4b"
    assert response.provider == "ollama"
    assert response.message.metadata["model"] == "qwen3:4b"
    assert response.message.metadata["provider"] == "ollama"

def test_agent_runtime_receives_agent_generation_budget():
    gateway = FakeGateway()

    class FakeAgentRuntime:
        def __init__(self):
            self.calls = []

        def run(self, user_input, **kwargs):
            self.calls.append(kwargs)
            return type(
                "AgentResult",
                (),
                {
                    "success": True,
                    "output": "agent response",
                    "model": "qwen3:4b",
                    "provider": "ollama",
                    "run_id": "agent-run-1",
                    "trace_id": "agent-trace-1",
                },
            )()

    agent_runtime = FakeAgentRuntime()
    service = ChatService(gateway, agent_runtime=agent_runtime)

    conversation = service.create_conversation(
        model="qwen3:4b",
        provider="ollama",
    )

    service.send_message(
        conversation.conversation_id,
        "Calculate 125 * 8.",
        use_agent=True,
    )

    assert agent_runtime.calls[0]["num_predict"] >= 1024


def test_failed_agent_result_is_not_persisted_as_assistant_message():
    gateway = FakeGateway()

    class FailedAgentRuntime:
        def run(self, user_input, **kwargs):
            return type(
                "AgentResult",
                (),
                {"success": False, "output": None, "error": "malformed response"},
            )()

    service = ChatService(gateway, agent_runtime=FailedAgentRuntime())
    conversation = service.create_conversation(model="qwen3:4b", provider="ollama")

    with pytest.raises(RuntimeError, match="malformed response"):
        service.send_message(
            conversation.conversation_id,
            "Use the agent.",
            use_agent=True,
        )

    assert not any(message.role == "assistant" for message in conversation.messages)
