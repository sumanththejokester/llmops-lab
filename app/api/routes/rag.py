import json
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import Field

from app.api.dependencies import ApplicationContainer, get_container
from app.core.config import settings
from app.api.schemas.common import ApiModel, ExecutionMetadata
from app.api.schemas.rag import (
    RAGConversationCreate,
    RAGConversationResponse,
    RAGMessageRequest,
    RAGMessageResponse,
)
from app.rag.loaders.document_loader import DocumentLoader
from app.rag.generation.models import RAGGenerationConfig
from app.rag_chat.models import RAGChatMessage
from app.security.auth import Principal, assert_tenant_access, current_principal, tenant_metadata

router = APIRouter(prefix="/api/v1/rag", tags=["rag"])
MAX_UPLOAD_BYTES = 5 * 1024 * 1024
SUPPORTED_EXTENSIONS = {".txt", ".md", ".markdown", ".pdf", ".docx"}


def _validate_file_signature(extension: str, content: bytes) -> None:
    if extension in {".txt", ".md", ".markdown"}:
        try:
            content.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise HTTPException(
                status_code=415,
                detail="Text documents must be valid UTF-8.",
            ) from exc
    elif extension == ".pdf" and not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=415,
            detail="PDF signature is invalid.",
        )
    elif extension == ".docx" and not content.startswith(b"PK"):
        raise HTTPException(
            status_code=415,
            detail="DOCX archive signature is invalid.",
        )


def _conversation(conversation) -> RAGConversationResponse:
    return RAGConversationResponse(
        conversation_id=conversation.conversation_id,
        title=conversation.title,
        document_id=conversation.document_id,
        document_filename=conversation.document_filename,
        provider=conversation.provider,
        model=conversation.model,
        messages=[message.to_dict() for message in conversation.messages],
    )


@router.post(
    "/conversations",
    response_model=RAGConversationResponse,
    status_code=201,
)
def create_rag_conversation(
    payload: RAGConversationCreate,
    container: ApplicationContainer = Depends(get_container),
    principal: Principal = Depends(current_principal),
):
    return _conversation(
        container.get_rag_chat().create_conversation(
            title=payload.title,
            provider=payload.provider,
            model=payload.model,
            metadata=tenant_metadata(principal),
        )
    )


@router.get("/conversations", response_model=list[RAGConversationResponse])
def list_rag_conversations(
    container: ApplicationContainer = Depends(get_container),
    principal: Principal = Depends(current_principal),
):
    return [_conversation(item) for item in container.get_rag_chat().list_conversations()
            if (settings.auth_mode.strip().lower() != "jwt" or (item.metadata or {}).get("tenant_id") == principal.tenant_id)]


@router.patch("/conversations/{conversation_id}", response_model=RAGConversationResponse)
def update_rag_conversation(conversation_id: str, payload: dict, container: ApplicationContainer = Depends(get_container), principal: Principal = Depends(current_principal)):
    service = container.get_rag_chat()
    conversation = service.get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="RAG conversation not found.")
    assert_tenant_access(principal, conversation.metadata)
    if "title" in payload:
        conversation = service.rename_conversation(conversation_id, str(payload["title"]))
    if "model" in payload or "provider" in payload:
        conversation = service.update_generation_target(conversation_id, model=str(payload.get("model", conversation.model)), provider=str(payload.get("provider", conversation.provider)))
    return _conversation(conversation)


@router.get(
    "/conversations/{conversation_id}",
    response_model=RAGConversationResponse,
)
def get_rag_conversation(
    conversation_id: str,
    container: ApplicationContainer = Depends(get_container),
    principal: Principal = Depends(current_principal),
):
    conversation = container.get_rag_chat().get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="RAG conversation not found.")
    assert_tenant_access(principal, conversation.metadata)
    return _conversation(conversation)


@router.delete("/conversations/{conversation_id}", status_code=204)
def delete_rag_conversation(
    conversation_id: str,
    container: ApplicationContainer = Depends(get_container),
    principal: Principal = Depends(current_principal),
):
    chat = container.get_rag_chat()
    conversation = chat.get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="RAG conversation not found.")
    assert_tenant_access(principal, conversation.metadata)
    if conversation.document_id:
        indexer = getattr(container.get_rag_service(), "persistent_indexer", None)
        if indexer is not None:
            indexer.delete(conversation.document_id)
    chat.delete_conversation(conversation_id)


@router.get("/conversations/{conversation_id}/documents")
def list_documents(
    conversation_id: str,
    container: ApplicationContainer = Depends(get_container),
    principal: Principal = Depends(current_principal),
):
    conversation = container.get_rag_chat().get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="RAG conversation not found.")
    assert_tenant_access(principal, conversation.metadata)
    if not conversation.document_id:
        return {"items": [], "total": 0}
    return {"items": [{"document_id": conversation.document_id,
                       "filename": conversation.document_filename}], "total": 1}


@router.post("/conversations/{conversation_id}/documents")
async def upload_document(
    conversation_id: str,
    file: UploadFile = File(...),
    container: ApplicationContainer = Depends(get_container),
    principal: Principal = Depends(current_principal),
):
    extension = Path(file.filename or "").suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail="Unsupported document type.",
        )

    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Document exceeds 5 MiB.")
    _validate_file_signature(extension, content)

    service = container.get_rag_chat()
    previous = service.get_conversation(conversation_id)
    if previous is None:
        raise HTTPException(status_code=404, detail="RAG conversation not found.")
    assert_tenant_access(principal, previous.metadata)
    destination = None
    try:
        destination = service.save_uploaded_document(
            conversation_id,
            Path(file.filename or "upload").name,
            content,
        )
        document = DocumentLoader().load(
            destination,
            source_name=Path(file.filename or "upload").name,
        )
        conversation = service.attach_document(
            conversation_id,
            document,
            destination,
        )
        if previous and previous.document_id and previous.document_id != document.document_id:
            indexer = getattr(container.get_rag_service(), "persistent_indexer", None)
            if indexer is not None:
                indexer.delete(previous.document_id)
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        if destination is not None:
            Path(destination).unlink(missing_ok=True)
        raise HTTPException(
            status_code=400,
            detail="Document parsing failed.",
        ) from exc

    return {
        "conversation": _conversation(conversation).model_dump(),
        "document_id": document.document_id,
        "filename": document.filename,
        "status": "processed",
    }


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=RAGMessageResponse,
)
def ask_rag(
    conversation_id: str,
    payload: RAGMessageRequest,
    request: Request,
    container: ApplicationContainer = Depends(get_container),
    principal: Principal = Depends(current_principal),
):
    conversation = container.get_rag_chat().get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="RAG conversation not found.")
    assert_tenant_access(principal, conversation.metadata)
    try:
        result = container.get_rag_chat().ask(
            conversation_id,
            payload.query,
            container.get_rag_service(),
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    citations = [
        citation.to_dict()
        if hasattr(citation, "to_dict")
        else citation
        for citation in getattr(result, "citations", [])
    ]
    metadata = getattr(result, "metadata", {}) or {}
    return RAGMessageResponse(
        answer=result.answer,
        citations=citations,
        metadata=metadata,
        execution=ExecutionMetadata(
            request_id=getattr(request.state, "request_id", None),
            actual_model=getattr(result, "model", None),
            provider=getattr(result, "provider", None),
            status="success",
        ),
    )


@router.post("/conversations/{conversation_id}/messages/stream")
def stream_rag(
    conversation_id: str,
    payload: RAGMessageRequest,
    request: Request,
    container: ApplicationContainer = Depends(get_container),
    principal: Principal = Depends(current_principal),
):
    chat = container.get_rag_chat()
    conversation = chat.get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="RAG conversation not found.")
    assert_tenant_access(principal, conversation.metadata)
    if not conversation.document_path:
        raise HTTPException(status_code=400, detail="Conversation does not have an attached document.")
    document_path = Path(conversation.document_path)
    if not document_path.exists():
        raise HTTPException(status_code=404, detail="Attached document is not available.")
    try:
        document = DocumentLoader().load(document_path, source_name=conversation.document_filename)
        document.document_id = conversation.document_id
        rag_service = container.get_rag_service()
        rag_service.prepare_document(document)
        history = [{"role": item.role, "content": item.content} for item in chat.get_conversation_history(conversation_id)]
        reranked = rag_service._retrieve_context(payload.query)
        context_result, citation_result, prompt_result = rag_service._build_prompt(payload.query, reranked, history)
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    config = RAGGenerationConfig(provider=conversation.provider, model=conversation.model)

    def events():
        answer: list[str] = []
        yield f"event: retrieval_complete\ndata: {json.dumps({'conversation_id': conversation_id, 'request_id': getattr(request.state, 'request_id', None), 'citations': [c.to_dict() if hasattr(c, 'to_dict') else c for c in citation_result.citations]})}\n\n"
        try:
            for event in rag_service.generation_service.stream(prompt_result, config=config):
                data = event.to_dict() if hasattr(event, "to_dict") else event
                if data.get("type") == "text_delta" and data.get("text"):
                    answer.append(data["text"])
                data.update({"conversation_id": conversation_id, "request_id": getattr(request.state, "request_id", None)})
                yield f"event: {data.get('type', 'message')}\ndata: {json.dumps(data)}\n\n"
            if answer:
                citations = [c.to_dict() if hasattr(c, "to_dict") else c for c in citation_result.citations]
                chat.add_message(conversation_id, RAGChatMessage(role="user", content=payload.query))
                chat.add_message(conversation_id, RAGChatMessage(role="assistant", content="".join(answer), citations=citations))
            else:
                data = {
                    "type": "error",
                    "error": "Provider completed without a visible assistant answer.",
                    "error_classification": "empty_user_answer",
                    "conversation_id": conversation_id,
                    "request_id": getattr(request.state, "request_id", None),
                }
                yield f"event: error\ndata: {json.dumps(data)}\n\n"
        except Exception as exc:
            data = {"type": "error", "error": f"{type(exc).__name__}: {exc}", "conversation_id": conversation_id,
                    "request_id": getattr(request.state, "request_id", None)}
            yield f"event: error\ndata: {json.dumps(data)}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})
