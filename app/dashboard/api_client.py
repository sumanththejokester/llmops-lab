"""Explicit API-mode client for the existing Streamlit chat workflow."""

import os
from datetime import datetime
from typing import Any

import httpx

from app.chat.models import ChatConversation, ChatMessage, ChatResponse
from app.rag_chat.models import RAGChatConversation, RAGChatMessage
from pathlib import Path
from types import SimpleNamespace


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


class ApiRAGChatService:
    """RAG conversation adapter used when Streamlit is configured for API mode."""

    def __init__(self, base_url: str | None = None, timeout: float = 60.0):
        self.base_url = (base_url or os.getenv("LLMOPS_API_BASE_URL", "http://127.0.0.1:8000")).rstrip("/")
        self.client = httpx.Client(base_url=self.base_url, timeout=timeout)
        self._uploads: dict[str, tuple[str, bytes]] = {}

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
    def _conversation(data):
        return RAGChatConversation(
            conversation_id=data["conversation_id"], title=data.get("title", "New RAG Chat"),
            document_id=data.get("document_id"), document_filename=data.get("document_filename"),
            provider=data.get("provider", "ollama"), model=data.get("model", "qwen3:4b"),
            messages=[RAGChatMessage.from_dict(item) for item in data.get("messages", [])],
        )

    def create_conversation(self, title="New RAG Chat", model=None, provider=None):
        return self._conversation(self._request("POST", "/api/v1/rag/conversations", json={"title": title, "model": model, "provider": provider}))

    def get_conversation(self, conversation_id):
        return self._conversation(self._request("GET", f"/api/v1/rag/conversations/{conversation_id}"))

    def list_conversations(self):
        return [self._conversation(item) for item in self._request("GET", "/api/v1/rag/conversations")]

    def search(self, query):
        query = query.strip().lower()
        items = self.list_conversations()
        if not query:
            return items
        return [item for item in items if query in item.title.lower() or any(query in message.content.lower() for message in item.messages)]

    def delete_conversation(self, conversation_id):
        self._request("DELETE", f"/api/v1/rag/conversations/{conversation_id}")

    def rename_conversation(self, conversation_id, title):
        return self._conversation(self._request("PATCH", f"/api/v1/rag/conversations/{conversation_id}", json={"title": title}))

    def update_generation_target(self, conversation_id, *, model, provider):
        return self._conversation(self._request("PATCH", f"/api/v1/rag/conversations/{conversation_id}", json={"model": model, "provider": provider}))

    def save_uploaded_document(self, conversation_id, filename, content):
        self._uploads[conversation_id] = (Path(filename).name, content)
        return Path(filename).name

    def attach_document(self, conversation_id, document, document_path):
        filename, content = self._uploads.pop(conversation_id)
        data = self._request("POST", f"/api/v1/rag/conversations/{conversation_id}/documents", files={"file": (filename, content, "application/octet-stream")})
        return self._conversation(data["conversation"])

    def get_conversation_history(self, conversation_id):
        return self.get_conversation(conversation_id).messages

    def ask(self, conversation_id, query, rag_service=None):
        data = self._request("POST", f"/api/v1/rag/conversations/{conversation_id}/messages", json={"query": query})
        return SimpleNamespace(answer=data["answer"], citations=data.get("citations", []), metadata=data.get("metadata", {}))

    def close(self):
        self.client.close()


class ApiAgentService:
    """Explicit API-mode agent adapter; failures are surfaced to the page."""
    def __init__(self, base_url: str | None = None, timeout: float = 60.0):
        self.base_url = (base_url or os.getenv("LLMOPS_API_BASE_URL", "http://127.0.0.1:8000")).rstrip("/")
        self.client = httpx.Client(base_url=self.base_url, timeout=timeout)

    def _request(self, method, path, **kwargs):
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

    def tools(self):
        return self._request("GET", "/api/v1/agents/tools").get("tools", [])

    def run(self, task: str, *, model=None, provider=None, allowed_tools=None, conversation_id=None):
        return self._request("POST", "/api/v1/agents/runs", json={"task": task, "model": model, "provider": provider, "allowed_tools": allowed_tools, "conversation_id": conversation_id})

    def submit_job(self, task: str, *, model=None, provider=None, allowed_tools=None, conversation_id=None, idempotency_key=None):
        headers = {"Idempotency-Key": idempotency_key} if idempotency_key else None
        return self._request("POST", "/api/v1/agents/runs/jobs", headers=headers, json={"task": task, "model": model, "provider": provider, "allowed_tools": allowed_tools, "conversation_id": conversation_id})

    def get_run(self, run_id):
        return self._request("GET", f"/api/v1/agents/runs/{run_id}")

    def trajectory(self, run_id):
        return self._request("GET", f"/api/v1/agents/runs/{run_id}/trajectory")

    def history(self, limit=50, offset=0):
        return self._request("GET", "/api/v1/agents/runs", params={"limit": limit, "offset": offset})

    def jobs(self):
        return self._request("GET", "/api/v1/jobs").get("items", [])

    def job(self, job_id):
        return self._request("GET", f"/api/v1/jobs/{job_id}")

    def cancel_job(self, job_id):
        return self._request("POST", f"/api/v1/jobs/{job_id}/cancel")

    def models(self, refresh=False):
        return self._request("GET", "/api/v1/models", params={"refresh": refresh})

    def runs(self, limit=100, offset=0):
        return self._request("GET", "/api/v1/runs", params={"limit": limit, "offset": offset})

    def route(self, prompt="Explain what LLMOps is.", **constraints):
        return self._request("POST", "/api/v1/routing/decisions", json={"prompt": prompt, **constraints})

    def close(self):
        self.client.close()
