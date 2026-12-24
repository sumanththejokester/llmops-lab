"""Explicit API-mode client for the existing Streamlit chat workflow."""

import os
from datetime import datetime
from typing import Any

import httpx

from app.chat.models import ChatConversation, ChatMessage, ChatResponse


class ApiClientError(RuntimeError):
    pass


class ApiChatService:
    """Small ChatService-compatible adapter; it never falls back to embedded inference."""

    def __init__(self, base_url: str | None = None, timeout: float = 30.0):
        self.base_url = (base_url or os.getenv("LLMOPS_API_BASE_URL", "http://127.0.0.1:8000")).rstrip("/")
        self.client = httpx.Client(base_url=self.base_url, timeout=timeout)
        self._conversations: dict[str, ChatConversation] = {}

    def _request(self, method: str, path: str, **kwargs):
        try:
            response = self.client.request(method, path, **kwargs)
        except httpx.HTTPError as exc:
            raise ApiClientError(f"API unavailable at {self.base_url}: {exc}") from exc
        if response.is_error:
            try:
                detail = response.json().get("error", {}).get("message") or response.text
            except ValueError:
                detail = response.text
            raise ApiClientError(f"API request failed ({response.status_code}): {detail}")
        return response.json() if response.content else None

    @staticmethod
    def _conversation(data: dict[str, Any]) -> ChatConversation:
        conversation = ChatConversation(
            conversation_id=data["conversation_id"], title=data.get("title"),
            model=data.get("model"), provider=data.get("provider"),
            use_auto_routing=data.get("use_auto_routing", False),
        )
        for item in data.get("messages", []):
            timestamp = item.get("timestamp")
            conversation.messages.append(ChatMessage(
                role=item["role"], content=item["content"],
                timestamp=datetime.fromisoformat(timestamp) if timestamp else datetime.now().astimezone(),
                metadata=item.get("metadata", {}),
            ))
        return conversation

    def create_conversation(self, model=None, provider=None, use_auto_routing=False, title=None):
        data = self._request("POST", "/api/v1/chat/conversations", json={"model": model, "provider": provider,
            "use_auto_routing": use_auto_routing, "title": title})
        result = self._conversation(data)
        self._conversations[result.conversation_id] = result
        return result

    def get_conversation(self, conversation_id):
        data = self._request("GET", f"/api/v1/chat/conversations/{conversation_id}")
        result = self._conversation(data)
        self._conversations[result.conversation_id] = result
        return result

    def list_conversations(self):
        data = self._request("GET", "/api/v1/chat/conversations")
        self._conversations = {item["conversation_id"]: self._conversation(item) for item in data}
        return list(self._conversations.values())

    def delete_conversation(self, conversation_id):
        self._request("DELETE", f"/api/v1/chat/conversations/{conversation_id}")
        self._conversations.pop(conversation_id, None)

    def rename_conversation(self, conversation_id, title):
        result = self._conversation(self._request("PATCH", f"/api/v1/chat/conversations/{conversation_id}", json={"title": title}))
        self._conversations[conversation_id] = result
        return result

    def send_message(self, conversation_id, content, *, model=None, provider=None, use_auto_routing=None, use_agent=False, **options):
        data = self._request("POST", f"/api/v1/chat/conversations/{conversation_id}/messages", json={
            "content": content, "model": model, "provider": provider,
            "use_auto_routing": use_auto_routing, "use_agent": use_agent, "options": options,
        })
        message_data = data["message"]
        message = ChatMessage(role=message_data["role"], content=message_data["content"], metadata=message_data.get("metadata", {}))
        conversation = self.get_conversation(conversation_id)
        return ChatResponse(conversation_id=conversation_id, message=message,
                            model=data["execution"].get("actual_model") or model or "unknown",
                            provider=data["execution"].get("provider") or provider or "unknown",
                            run_id=data["execution"].get("run_id"), trace_id=data["execution"].get("trace_id"),
                            routing_reason=data.get("routing_reason"), metadata=data.get("metadata", {}))

    def close(self):
        self.client.close()
