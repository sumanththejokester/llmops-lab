from typing import Any
from uuid import uuid4

from app.agent.runtime import AgentRuntime
from app.chat.models import (
    ChatConversation,
    ChatResponse,
)
from app.models.gateway import ModelGateway
from app.models.router import RoutingRequest
from app.persistence.repositories import ConversationRepository, InMemoryConversationRepository


class ChatService:
    """Application service for stateful model conversations."""

    def __init__(
        self,
        gateway: ModelGateway,
        agent_runtime: AgentRuntime | None = None,
        conversation_repository: ConversationRepository | None = None,
    ):
        self.gateway = gateway
        self.agent_runtime = agent_runtime
        self._repository = conversation_repository or InMemoryConversationRepository()

    @staticmethod
    def _summarize_title(content: str) -> str:
        cleaned = " ".join(content.strip().split())
        if not cleaned:
            return "New Chat"

        title = cleaned[:28].strip()
        if len(cleaned) > 28:
            title = f"{title}..."
        return title or "New Chat"

    def create_conversation(
        self,
        model: str | None = None,
        provider: str | None = None,
        use_auto_routing: bool = False,
        title: str | None = None,
        metadata: dict | None = None,
    ) -> ChatConversation:
        if use_auto_routing:
            model = None
            provider = None

        conversation = ChatConversation(
            conversation_id=str(uuid4()),
            model=model,
            provider=provider,
            use_auto_routing=use_auto_routing,
            title=title or "New Chat",
            metadata=metadata or {},
        )

        self._repository.save(conversation)

        return conversation

    def get_conversation(
        self,
        conversation_id: str,
    ) -> ChatConversation:
        try:
            return self._repository.get(conversation_id)
        except KeyError as exc:
            raise KeyError(
                f"Conversation not found: {conversation_id}"
            ) from exc

    def delete_conversation(
        self,
        conversation_id: str,
    ) -> None:
        self._repository.delete(conversation_id)

    def rename_conversation(
        self,
        conversation_id: str,
        title: str,
    ) -> ChatConversation:
        conversation = self.get_conversation(conversation_id)
        cleaned = " ".join((title or "").strip().split())
        conversation.title = cleaned[:40] if cleaned else "New Chat"
        self._repository.save(conversation)
        return conversation

    def list_conversations(self) -> list[ChatConversation]:
        return self._repository.list()

    def restore_conversation(self, conversation: ChatConversation) -> ChatConversation:
        """Restore a previously serialized conversation through the repository."""
        if not isinstance(conversation, ChatConversation):
            raise TypeError("conversation must be a ChatConversation.")
        self._repository.save(conversation)
        return conversation

    def send_message(
        self,
        conversation_id: str,
        content: str,
        *,
        model: str | None = None,
        provider: str | None = None,
        use_auto_routing: bool | None = None,
        use_agent: bool = False,
        **generation_kwargs: Any,
    ) -> ChatResponse:
        if not isinstance(content, str):
            raise TypeError("content must be a string.")

        if not content.strip():
            raise ValueError("content must not be empty.")

        conversation = self.get_conversation(conversation_id)

        if conversation.title in {None, "New Chat"}:
            conversation.title = self._summarize_title(content)

        if model is not None:
            conversation.model = model
            conversation.use_auto_routing = False

        if provider is not None:
            conversation.provider = provider

        if use_auto_routing is not None:
            conversation.use_auto_routing = use_auto_routing

            if use_auto_routing:
                conversation.model = None
                conversation.provider = None

        conversation.add_message(
            role="user",
            content=content,
        )
        self._repository.save(conversation)
        
        if use_agent:
            if self.agent_runtime is None:
                raise RuntimeError("Agent runtime is not configured.")
            
            generation_kwargs.setdefault("num_predict", 2048)
            agent_result = self.agent_runtime.run(
                content,
                model=conversation.model,
                provider=conversation.provider,
                **generation_kwargs,
            )

            if not getattr(agent_result, "success", False) or not isinstance(
                getattr(agent_result, "output", None), str
            ) or not agent_result.output.strip():
                error = getattr(agent_result, "error", None) or "Agent execution failed."
                raise RuntimeError(error)

            response_model = getattr(
                agent_result,
                "model",
                conversation.model,
            ) or conversation.model or "unknown"

            response_provider = getattr(
                agent_result,
                "provider",
                conversation.provider,
            ) or conversation.provider or "unknown"

            routing_reason = None

            metadata = {
                "history_messages": conversation.message_count,
                "agent": True,
            }

            run_id = getattr(agent_result, "run_id", None)
            trace_id = getattr(agent_result, "trace_id", None)

            assistant_message = conversation.add_message(
                role="assistant",
                content=agent_result.output,
                metadata={
                    "model": response_model,
                    "provider": response_provider,
                    "run_id": run_id,
                    "trace_id": trace_id,
                    "agent": True,
                },
            )
            self._repository.save(conversation)

            return ChatResponse(
                conversation_id=conversation.conversation_id,
                message=assistant_message,
                model=response_model,
                provider=response_provider,
                run_id=run_id,
                trace_id=trace_id,
                routing_reason=routing_reason,
                metadata=metadata,
            )

        prompt = self._build_prompt(conversation)

        if conversation.use_auto_routing:
            result = self._generate_routed(
                prompt=prompt,
                conversation=conversation,
                **generation_kwargs,
            )

            actual_model = getattr(result.generation, "actual_model", None)
            requested_model = getattr(result.generation, "requested_model", None)
            response_model = actual_model or result.generation.model
            response_provider = result.generation.provider

            routing_reason = result.routing_decision.reason

            metadata = {
                "routing": result.routing_decision.metadata,
                "history_messages": conversation.message_count,
                "requested_model": requested_model or result.routing_decision.model,
                "actual_model": actual_model or result.generation.model,
                "finish_reason": getattr(result.generation, "finish_reason", None),
                "prompt_tokens": getattr(result.generation, "prompt_tokens", None),
                "completion_tokens": getattr(result.generation, "completion_tokens", None),
                "total_tokens": getattr(result.generation, "total_tokens", None),
                "reasoning_tokens": getattr(result.generation, "reasoning_tokens", None),
            }

            run_id = result.run_id
            trace_id = result.trace_id

        else:
            response_model = conversation.model
            response_provider = conversation.provider

            result = self.gateway.generate_with_context(
                prompt=prompt,
                model=response_model,
                provider=response_provider,
                **generation_kwargs,
            )

            actual_model = getattr(result.generation, "actual_model", None)
            requested_model = getattr(result.generation, "requested_model", None)
            response_model = actual_model or result.generation.model
            response_provider = result.generation.provider

            routing_reason = None

            metadata = {
                "history_messages": conversation.message_count,
                "requested_model": requested_model or conversation.model,
                "actual_model": actual_model or result.generation.model,
                "finish_reason": getattr(result.generation, "finish_reason", None),
                "prompt_tokens": getattr(result.generation, "prompt_tokens", None),
                "completion_tokens": getattr(result.generation, "completion_tokens", None),
                "total_tokens": getattr(result.generation, "total_tokens", None),
                "reasoning_tokens": getattr(result.generation, "reasoning_tokens", None),
            }

            run_id = result.run_id
            trace_id = result.trace_id

        if not isinstance(result.generation.text, str) or not result.generation.text.strip():
            raise RuntimeError(
                "Provider completed without a visible assistant answer."
            )

        assistant_message = conversation.add_message(
            role="assistant",
            content=result.generation.text,
            metadata={
                "model": response_model,
                "provider": response_provider,
                "run_id": run_id,
                "trace_id": trace_id,
            },
        )
        self._repository.save(conversation)

        return ChatResponse(
            conversation_id=conversation.conversation_id,
            message=assistant_message,
            model=response_model,
            provider=response_provider,
            run_id=run_id,
            trace_id=trace_id,
            routing_reason=routing_reason,
            metadata=metadata,
        )

    def _generate_routed(
        self,
        prompt: str,
        conversation: ChatConversation,
        **generation_kwargs: Any,
    ):
        routing_request = RoutingRequest(
            prompt=prompt,
        )

        return self.gateway.generate_routed(
            prompt=prompt,
            routing_request=routing_request,
            **generation_kwargs,
        )

    @staticmethod
    def _build_prompt(
        conversation: ChatConversation,
    ) -> str:
        lines: list[str] = []

        lines.append(
            "SYSTEM: You are a helpful assistant. Do not reveal your chain-of-thought or hidden reasoning. "
            "Answer only with the final response for the current user. Keep replies concise and conversational."
        )

        for message in conversation.messages:
            role = message.role.upper()
            lines.append(
                f"{role}: {message.content}"
            )

        lines.append("ASSISTANT:")

        return "\n\n".join(lines)

