import json

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse

from app.api.dependencies import ApplicationContainer, get_container
from app.core.config import settings
from app.api.schemas.chat import (
    ChatMessageResponse,
    ConversationCreate,
    ConversationResponse,
    ConversationUpdate,
    MessageCreate,
    MessageResponse,
)
from app.api.schemas.common import ExecutionMetadata
from app.security.auth import Principal, assert_tenant_access, current_principal, tenant_metadata

router = APIRouter(prefix="/api/v1/chat", tags=["chat"])


def _message(message) -> ChatMessageResponse:
    return ChatMessageResponse(
        role=message.role,
        content=message.content,
        timestamp=message.timestamp,
        metadata=message.metadata,
    )


def _conversation(conversation) -> ConversationResponse:
    return ConversationResponse(
        conversation_id=conversation.conversation_id,
        title=conversation.title,
        model=conversation.model,
        provider=conversation.provider,
        use_auto_routing=conversation.use_auto_routing,
        messages=[_message(item) for item in conversation.messages],
        message_count=conversation.message_count,
    )


@router.post("/conversations", response_model=ConversationResponse, status_code=201)
def create_conversation(
    payload: ConversationCreate,
    container: ApplicationContainer = Depends(get_container),
    principal: Principal = Depends(current_principal),
):
    return _conversation(
        container.chat.create_conversation(
            model=payload.model,
            provider=payload.provider,
            use_auto_routing=payload.use_auto_routing,
            title=payload.title,
            metadata=tenant_metadata(principal),
        )
    )


@router.get("/conversations", response_model=list[ConversationResponse])
def list_conversations(
    container: ApplicationContainer = Depends(get_container),
    principal: Principal = Depends(current_principal),
):
    return [_conversation(item) for item in container.chat.list_conversations()
            if (settings.auth_mode.strip().lower() != "jwt" or (item.metadata or {}).get("tenant_id") == principal.tenant_id)]


@router.get(
    "/conversations/{conversation_id}",
    response_model=ConversationResponse,
)
def get_conversation(
    conversation_id: str,
    container: ApplicationContainer = Depends(get_container),
    principal: Principal = Depends(current_principal),
):
    try:
        conversation = container.chat.get_conversation(conversation_id)
        assert_tenant_access(principal, conversation.metadata)
        return _conversation(conversation)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.patch(
    "/conversations/{conversation_id}",
    response_model=ConversationResponse,
)
def rename_conversation(
    conversation_id: str,
    payload: ConversationUpdate,
    container: ApplicationContainer = Depends(get_container),
    principal: Principal = Depends(current_principal),
):
    try:
        assert_tenant_access(principal, container.chat.get_conversation(conversation_id).metadata)
        with container.conversation_lock:
            return _conversation(
                container.chat.rename_conversation(
                    conversation_id,
                    payload.title,
                )
            )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.delete("/conversations/{conversation_id}", status_code=204)
def delete_conversation(
    conversation_id: str,
    container: ApplicationContainer = Depends(get_container),
    principal: Principal = Depends(current_principal),
):
    try:
        assert_tenant_access(principal, container.chat.get_conversation(conversation_id).metadata)
        with container.conversation_lock:
            container.chat.delete_conversation(conversation_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=MessageResponse,
)
def send_message(
    conversation_id: str,
    payload: MessageCreate,
    request: Request,
    container: ApplicationContainer = Depends(get_container),
    principal: Principal = Depends(current_principal),
):
    options = payload.options.model_dump(exclude_none=True)
    try:
        assert_tenant_access(principal, container.chat.get_conversation(conversation_id).metadata)
        with container.conversation_lock:
            result = container.chat.send_message(
                conversation_id,
                payload.content,
                model=payload.model,
                provider=payload.provider,
                use_auto_routing=payload.use_auto_routing,
                use_agent=payload.use_agent,
                **options,
            )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return MessageResponse(
        conversation_id=result.conversation_id,
        message=_message(result.message),
        execution=ExecutionMetadata(
            request_id=getattr(request.state, "request_id", None),
            run_id=result.run_id,
            trace_id=result.trace_id,
            requested_model=result.metadata.get("requested_model") or payload.model,
            actual_model=result.metadata.get("actual_model") or result.model,
            provider=result.provider,
            prompt_tokens=result.metadata.get("prompt_tokens"),
            completion_tokens=result.metadata.get("completion_tokens"),
            total_tokens=result.metadata.get("total_tokens"),
            finish_reason=result.metadata.get("finish_reason"),
            status="success",
        ),
        routing_reason=result.routing_reason,
        metadata=result.metadata,
    )


@router.post("/conversations/{conversation_id}/messages/stream")
def stream_message(
    conversation_id: str,
    payload: MessageCreate,
    request: Request,
    container: ApplicationContainer = Depends(get_container),
    principal: Principal = Depends(current_principal),
):
    """Stream native provider deltas and commit one assistant message on completion."""
    try:
        conversation = container.chat.get_conversation(conversation_id)
        assert_tenant_access(principal, conversation.metadata)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    if payload.use_agent or payload.use_auto_routing:
        raise HTTPException(status_code=400, detail="Streaming requires an explicit non-agent model route.")
    model = payload.model or conversation.model
    provider = payload.provider or conversation.provider
    if not model or not provider:
        raise HTTPException(status_code=400, detail="Streaming requires provider and model.")
    with container.conversation_lock:
        conversation.add_message(role="user", content=payload.content)
        container.chat._repository.save(conversation)
        prompt = container.chat._build_prompt(conversation)
    options = payload.options.model_dump(exclude_none=True)

    def events():
        answer: list[str] = []
        provider_completed = False
        completion_metadata = {}
        finish_reason = None
        actual_model = model
        try:
            for event in container.gateway.stream(prompt, model=model, provider=provider, **options):
                data = event.to_dict() if hasattr(event, "to_dict") else event
                if data.get("type") == "text_delta" and data.get("text"):
                    answer.append(data["text"])
                if data.get("type") == "completed":
                    provider_completed = True
                    completion_metadata = data.get("metadata") or {}
                    finish_reason = data.get("finish_reason")
                event_model = (data.get("metadata") or {}).get("actual_model")
                if event_model:
                    actual_model = event_model
                data["conversation_id"] = conversation_id
                data["request_id"] = getattr(request.state, "request_id", None)
                yield f"event: {data.get('type', 'message')}\ndata: {json.dumps(data)}\n\n"
            if answer:
                with container.conversation_lock:
                    conversation.add_message(
                        role="assistant",
                        content="".join(answer),
                        metadata={
                            "requested_model": model,
                            "actual_model": actual_model,
                            "provider": provider,
                            "provider_completed": provider_completed,
                            "finish_reason": finish_reason,
                            "usage": completion_metadata.get("usage"),
                        },
                    )
                    container.chat._repository.save(conversation)
            else:
                error = {
                    "type": "error",
                    "error": "Provider completed without a visible assistant answer.",
                    "error_classification": "empty_user_answer",
                    "provider_completed": provider_completed,
                    "provider_metadata": completion_metadata,
                    "conversation_id": conversation_id,
                    "request_id": getattr(request.state, "request_id", None),
                }
                yield f"event: error\ndata: {json.dumps(error)}\n\n"
        except Exception as exc:
            data = {"type": "error", "error": f"{type(exc).__name__}: {exc}", "conversation_id": conversation_id,
                    "request_id": getattr(request.state, "request_id", None)}
            yield f"event: error\ndata: {json.dumps(data)}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})
