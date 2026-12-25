import os
import tempfile
from pathlib import Path

import streamlit as st

from app.rag.citations.builder import CitationBuilder
from app.rag.chunking.recursive import RecursiveChunkingStrategy
from app.rag.context.builder import DefaultContextBuilder
from app.rag.generation.service import RAGGenerationService
from app.rag.loaders.document_loader import DocumentLoader
from app.rag.models import DocumentChunk
from app.rag.prompting.builder import DefaultPromptBuilder
from app.rag.reranking.cross_encoder import CrossEncoderReranker
from app.rag.retrieval.bm25 import BM25RetrievalEngine
from app.rag.retrieval.dense import DenseRetrievalEngine
from app.rag.retrieval.hybrid import HybridRetrievalEngine
from app.rag.retrieval.pipeline import RetrievalRerankingPipeline
from app.rag.service import RAGService
from app.rag.vectorstore.in_memory import InMemoryVectorStore
from app.rag.vectorstore.qdrant import QdrantVectorStore
from app.rag.vectorstore.document_repository import DocumentRepository
from app.rag.embeddings.sentence_transformer import SentenceTransformerProvider
from app.rag.embeddings.cached import CachingEmbeddingProvider
from app.core.coordination import CacheCoordinator, build_coordination_backend
from app.models.factory import build_model_gateway
from app.dashboard.routing_data import build_default_registry
from app.rag_chat.service import RAGChatService
from app.dashboard.api_client import ApiRAGChatService

def initialize_rag_state() -> None:
    """Initialize persistent RAG chat state."""

    if "rag_chat_service" not in st.session_state:
        mode = os.getenv("LLMOPS_DASHBOARD_MODE", os.getenv("LLMOPS_EXECUTION_MODE", "embedded")).strip().lower()
        st.session_state.rag_chat_service = ApiRAGChatService() if mode == "api" else RAGChatService()

    if "rag_service" not in st.session_state:
        st.session_state.rag_service = None

    if "active_rag_conversation_id" not in st.session_state:
        st.session_state.active_rag_conversation_id = None

def get_rag_chat_service() -> RAGChatService:
    """Return the persistent RAG chat service."""

    return st.session_state.rag_chat_service

def get_active_rag_conversation():
    """Return the currently selected RAG conversation."""

    conversation_id = (
        st.session_state.active_rag_conversation_id
    )

    if not conversation_id:
        return None

    return get_rag_chat_service().get_conversation(
        conversation_id
    )


def get_available_rag_models() -> list[str]:
    """Return enabled provider/model pairs available to RAG Chat."""
    return sorted(
        f"{route.provider}/{route.model}"
        for route in build_default_registry().list(enabled_only=True)
    )


def apply_rag_model_selection(conversation, selection: str) -> None:
    if "/" not in selection:
        return

    provider, model = selection.split("/", 1)
    if (
        conversation.provider == provider
        and conversation.model == model
    ):
        return

    get_rag_chat_service().update_generation_target(
        conversation.conversation_id,
        provider=provider,
        model=model,
    )
    conversation.provider = provider
    conversation.model = model
    
def ensure_active_rag_conversation():
    """Ensure that a RAG conversation is selected."""

    conversation = get_active_rag_conversation()

    if conversation is not None:
        return conversation

    service = get_rag_chat_service()

    conversations = service.list_conversations()

    if conversations:
        conversation = conversations[0]
    else:
        conversation = service.create_conversation()

    st.session_state.active_rag_conversation_id = (
        conversation.conversation_id
    )

    return conversation

def create_new_rag_conversation() -> None:
    """Create and select a new RAG conversation."""

    service = get_rag_chat_service()

    conversation = service.create_conversation(
        title="New RAG Chat",
    )

    st.session_state.active_rag_conversation_id = (
        conversation.conversation_id
    )

    # The new conversation has no indexed document.
    st.session_state.rag_service = None


def render_rag_chat_sidebar() -> None:
    """Render the RAG chat sidebar using the same UX as the normal Chat sidebar."""

    service = get_rag_chat_service()

    with st.sidebar:
        st.markdown(
            """
            <style>
            .rag-chat-shell {
                margin-top: 0.15rem;
            }

            .rag-new-chat-pill {
                margin-bottom: 0.65rem;
            }

            .rag-chat-search {
                margin-bottom: 0.55rem;
            }

            .rag-chat-row {
                margin-bottom: 0.18rem;
            }

            .rag-chat-document {
                display: block;
                margin-top: 2px;
                color: #8f9aa6;
                font-size: 0.72rem;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
            }

            /* Normal conversation row */
            [class*="st-key-rag-chat-row-"] {
                border-radius: 9px;
                padding: 2px;
                margin-bottom: 2px;
            }

            /* Active conversation */
            [class*="st-key-rag-chat-row-active-"] {
                border: 1px solid rgba(46, 204, 113, 0.75);
                border-radius: 9px;
                padding: 2px;
                background: rgba(46, 204, 113, 0.06);
            }

            [class*="st-key-rag-chat-row-active-"] button {
                background: transparent !important;
            }

            /* Conversation buttons */
            [class*="st-key-rag-chat-row-"] [data-testid="stBaseButton-secondary"],
            [class*="st-key-rag-chat-row-"] [data-testid="baseButton-secondary"] {
                border: 1px solid transparent !important;
                background: transparent !important;
                box-shadow: none !important;
                text-align: left !important;
            }

            [class*="st-key-rag-chat-row-"] [data-testid="stBaseButton-secondary"]:hover,
            [class*="st-key-rag-chat-row-"] [data-testid="baseButton-secondary"]:hover {
                background: rgba(255,255,255,0.06) !important;
                border-color: rgba(255,255,255,0.10) !important;
            }

            /* Active conversation button */
            [class*="st-key-rag-chat-row-active-"] [data-testid="stBaseButton-secondary"],
            [class*="st-key-rag-chat-row-active-"] [data-testid="baseButton-secondary"] {
                color: #f3f5f7 !important;
            }

            /* Rename/delete icon buttons */
            [class*="st-key-rag-chat-row-"] [data-testid="stBaseButton-tertiary"],
            [class*="st-key-rag-chat-row-"] [data-testid="baseButton-tertiary"] {
                min-height: 36px;
                width: 36px;
                padding: 0 !important;
                border-radius: 8px;
                background: transparent !important;
                border: 1px solid transparent !important;
                color: #8f9aa6 !important;
                box-shadow: none !important;
            }

            [class*="st-key-rag-chat-row-"] [data-testid="stBaseButton-tertiary"]:hover,
            [class*="st-key-rag-chat-row-"] [data-testid="baseButton-tertiary"]:hover {
                background: rgba(255,255,255,0.07) !important;
                border-color: rgba(255,255,255,0.10) !important;
                color: #f3f5f7 !important;
            }

            /* Delete hover */
            [class*="st-key-rag-chat-row-"] [data-testid="stButton"]:last-child button:hover {
                background: rgba(255, 89, 89, 0.10) !important;
                border-color: rgba(255, 89, 89, 0.28) !important;
                color: #ff6b6b !important;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("<div class='rag-chat-shell'>", unsafe_allow_html=True)

        # ---------------------------------------------------------
        # New Chat
        # ---------------------------------------------------------
        st.markdown("<div class='rag-new-chat-pill'>", unsafe_allow_html=True)

        if st.button(
            ":material/add: New Chat",
            key="rag-sidebar-new-chat",
            width="stretch",
        ):
            create_new_rag_conversation()
            st.rerun()

        st.markdown("</div>", unsafe_allow_html=True)

        # ---------------------------------------------------------
        # Search
        # ---------------------------------------------------------
        st.markdown("<div class='rag-chat-search'>", unsafe_allow_html=True)

        search_term = st.text_input(
            "Search chats",
            value=st.session_state.get("rag_chat_search_query", ""),
            key="rag_chat_search_query",
            placeholder="Search chats",
            label_visibility="collapsed",
        )

        st.markdown("</div>", unsafe_allow_html=True)

        # ---------------------------------------------------------
        # Conversations
        # ---------------------------------------------------------
        conversations = list(reversed(service.list_conversations()))

        if search_term.strip():
            term = search_term.strip().lower()

            conversations = [
                conversation
                for conversation in conversations
                if (
                    term in (conversation.title or "").lower()
                    or term in (conversation.document_filename or "").lower()
                )
            ]

        if conversations:
            for rag_conversation in conversations:

                is_current = (
                    rag_conversation.conversation_id
                    == st.session_state.active_rag_conversation_id
                )

                title = rag_conversation.title or "New RAG Chat"

                with st.container(
                    key=(
                        f"rag-chat-row-active-{rag_conversation.conversation_id}"
                        if is_current
                        else f"rag-chat-row-{rag_conversation.conversation_id}"
                    )
                ):
                    main_col, rename_col, delete_col = st.columns(
                        [5.5, 1, 1]
                    )

                    # -------------------------------------------------
                    # Main conversation button
                    # -------------------------------------------------
                    with main_col:

                        if rag_conversation.document_filename:
                            label = (
                                f"{title}\n"
                                f"📄 {rag_conversation.document_filename}"
                            )
                        else:
                            label = title

                        if st.button(
                            label,
                            key=(
                                f"rag-chat-history-"
                                f"{rag_conversation.conversation_id}"
                            ),
                            width="stretch",
                            type="secondary",
                        ):
                            st.session_state.active_rag_conversation_id = (
                                rag_conversation.conversation_id
                            )

                            # The active document may have changed.
                            st.session_state.rag_service = None

                            st.rerun()

                    # -------------------------------------------------
                    # Rename
                    # -------------------------------------------------
                    with rename_col:

                        if st.button(
                            ":material/edit:",
                            key=(
                                f"rag-rename-"
                                f"{rag_conversation.conversation_id}"
                            ),
                            help="Rename chat",
                            width="stretch",
                            type="tertiary",
                        ):
                            st.session_state.rag_rename_id = (
                                rag_conversation.conversation_id
                            )

                            rename_rag_chat_dialog(
                                rag_conversation.conversation_id
                            )

                    # -------------------------------------------------
                    # Delete
                    # -------------------------------------------------
                    with delete_col:

                        if st.button(
                            ":material/delete:",
                            key=(
                                f"rag-delete-"
                                f"{rag_conversation.conversation_id}"
                            ),
                            help="Delete chat",
                            width="stretch",
                            type="tertiary",
                        ):
                            if rag_conversation.document_id and st.session_state.get("rag_service") is not None:
                                indexer = getattr(st.session_state.rag_service, "persistent_indexer", None)
                                if indexer is not None:
                                    indexer.delete(rag_conversation.document_id)
                            service.delete_conversation(
                                rag_conversation.conversation_id
                            )

                            if (
                                st.session_state.active_rag_conversation_id
                                == rag_conversation.conversation_id
                            ):
                                st.session_state.active_rag_conversation_id = (
                                    None
                                )
                                st.session_state.rag_service = None

                            st.rerun()

        else:
            st.caption("No matching chats yet.")

        st.markdown("</div>", unsafe_allow_html=True)
        
@st.dialog("Rename RAG Chat")
def rename_rag_chat_dialog(conversation_id: str) -> None:
    service = get_rag_chat_service()
    conversation = service.get_conversation(conversation_id)

    if conversation is None:
        st.error("Conversation not found.")
        return

    new_title = st.text_input(
        "Chat name",
        value=conversation.title or "New RAG Chat",
        max_chars=40,
    )

    col1, col2 = st.columns(2)

    with col1:
        if st.button(
            "Cancel",
            width="stretch",
        ):
            st.rerun()

    with col2:
        if st.button(
            "Save",
            width="stretch",
            type="primary",
        ):
            title = " ".join(new_title.strip().split())[:40]

            if not title:
                st.error("Chat name cannot be empty.")
                return

            service.rename_conversation(
                conversation_id,
                title,
            )

            st.rerun()

def build_rag_service(document_repository=None, coordination_backend=None):
    from app.core.config import settings
    coordination = coordination_backend or build_coordination_backend(settings)
    embedding_provider = CachingEmbeddingProvider(
        SentenceTransformerProvider(),
        coordination,
        ttl_seconds=settings.embedding_cache_ttl_seconds,
        lock_seconds=settings.cache_lock_seconds,
        wait_seconds=settings.cache_lock_wait_seconds,
        fail_open=settings.cache_failure_mode == "compute_through",
    )
    vector_store = (
        QdrantVectorStore(
            url=settings.qdrant_url,
            collection_name=settings.qdrant_collection,
            timeout=settings.qdrant_timeout,
            hnsw_m=settings.qdrant_hnsw_m,
            hnsw_ef_construct=settings.qdrant_hnsw_ef_construct,
        )
        if settings.vector_backend == "qdrant" else InMemoryVectorStore()
    )

    dense_engine = DenseRetrievalEngine(
        embedding_provider=embedding_provider,
        vector_store=vector_store,
    )

    # BM25 requires document chunks, so it is initialized
    # when the first document is prepared.
    #
    # RAGService._prepare_document() will update it through
    # the retrieval pipeline's set_chunks() method.
    #
    # We need a temporary valid chunk because BM25 does not
    # allow an empty index.
    placeholder_chunk = DocumentChunk(
        chunk_id="__placeholder__",
        document_id="__placeholder__",
        content="placeholder",
        chunk_index=0,
    )

    bm25_engine = BM25RetrievalEngine(
        [placeholder_chunk]
    )

    hybrid_engine = HybridRetrievalEngine(
        dense_engine=dense_engine,
        bm25_engine=bm25_engine,
    )

    reranker = CrossEncoderReranker()

    retrieval_pipeline = RetrievalRerankingPipeline(
        retrieval_engine=hybrid_engine,
        reranker=reranker,
    )

    gateway = build_model_gateway()

    generation_service = RAGGenerationService(
        gateway=gateway,
    )

    return RAGService(
        chunker=RecursiveChunkingStrategy(),
        embedding_provider=embedding_provider,
        vector_store=vector_store,
        retrieval_pipeline=retrieval_pipeline,
        reranker=reranker,
        context_builder=DefaultContextBuilder(),
        citation_builder=CitationBuilder(),
        prompt_builder=DefaultPromptBuilder(),
        generation_service=generation_service,
        document_repository=document_repository,
        coordination_backend=coordination,
    )


def load_uploaded_document(uploaded_file):
    """Convert a Streamlit upload into a RAG Document."""

    suffix = Path(uploaded_file.name).suffix.lower()

    supported_extensions = {
        ".txt",
        ".md",
        ".markdown",
        ".pdf",
        ".docx",
    }

    if suffix not in supported_extensions:
        raise ValueError(
            "Unsupported file type. "
            "Please upload TXT, Markdown, PDF, or DOCX."
        )

    with tempfile.NamedTemporaryFile(
        delete=False,
        suffix=suffix,
    ) as temp_file:
        temp_file.write(uploaded_file.getvalue())
        temp_path = Path(temp_file.name)

    try:
        loader = DocumentLoader()
        return loader.load(
            temp_path,
            source_name=uploaded_file.name,
        )
    finally:
        temp_path.unlink(missing_ok=True)


def render_citations(result) -> None:
    """Render citations returned by the RAG pipeline."""

    citations = getattr(result, "citations", None) or []

    if not citations:
        return

    st.subheader("Sources")

    for citation in citations:
        source = citation.source or "Unknown source"
        page = citation.page

        if page is not None:
            source_text = f"{source} — page {page}"
        else:
            source_text = source

        with st.expander(
            f"[{citation.rank}] {source_text}"
        ):
            st.caption(
                f"Chunk: `{citation.chunk_id}`"
            )

            st.caption(
                f"Score: `{citation.score:.4f}`"
            )


def render_rag_chat() -> None:
    """Render the persistent multi-turn RAG Chat UI."""

    initialize_rag_state()

    conversation = ensure_active_rag_conversation()

    render_rag_chat_sidebar()

    st.title(conversation.title)

    available_models = get_available_rag_models()
    current_model = f"{conversation.provider}/{conversation.model}"
    if current_model not in available_models:
        available_models.insert(0, current_model)

    selected_model = st.selectbox(
        "Model",
        available_models,
        index=available_models.index(current_model),
        key=f"rag-model-{conversation.conversation_id}",
    )
    apply_rag_model_selection(conversation, selected_model)

    # ---------------------------------------------------------
    # Document
    # ---------------------------------------------------------

    if conversation.document_filename:
        st.caption(
            f"📄 {conversation.document_filename}"
        )

    uploaded_file = st.file_uploader(
        "Upload a document",
        type=[
            "txt",
            "md",
            "markdown",
            "pdf",
            "docx",
        ],
        help=(
            "Supported formats: TXT, Markdown, PDF, and DOCX."
        ),
        key=f"rag-upload-{conversation.conversation_id}",
    )

    if uploaded_file is not None:

        # Only process a newly selected document.
        already_attached = (
            conversation.document_filename
            == uploaded_file.name
        )

        if not already_attached:

            with st.spinner(
                "Saving and indexing document..."
            ):
                try:
                    chat_service = get_rag_chat_service()

                    # 1. Persist the uploaded file.
                    document_path = (
                        chat_service.save_uploaded_document(
                            conversation.conversation_id,
                            uploaded_file.name,
                            uploaded_file.getvalue(),
                        )
                    )

                    # API mode uploads and indexes through FastAPI; embedded mode
                    # retains the existing local loader/indexer path.
                    if isinstance(chat_service, ApiRAGChatService):
                        conversation = chat_service.attach_document(conversation.conversation_id, None, document_path)
                        st.session_state.rag_service = None
                        st.rerun()

                    previous_document_id = conversation.document_id

                    # 2. Load it into the RAG Document model.
                    loader = DocumentLoader()

                    document = loader.load(
                        document_path,
                        source_name=uploaded_file.name,
                    )

                    # 3. Attach document to conversation.
                    conversation = (
                        chat_service.attach_document(
                            conversation.conversation_id,
                            document,
                            document_path,
                        )
                    )
                    if previous_document_id and previous_document_id != document.document_id:
                        indexer = getattr(st.session_state.get("rag_service"), "persistent_indexer", None)
                        if indexer is not None:
                            indexer.delete(previous_document_id)

                    # 4. Build RAG engine if necessary.
                    if st.session_state.rag_service is None:
                        st.session_state.rag_service = (
                            build_rag_service()
                        )

                    # 5. Index exactly once.
                    with st.spinner(
                        "Indexing document..."
                    ):
                        st.session_state.rag_service.prepare_document(
                            document
                        )

                    st.success(
                        f"Loaded `{uploaded_file.name}`"
                    )

                    st.rerun()

                except Exception as exc:
                    st.error(
                        f"Document processing failed: {exc}"
                    )
                    return

    # ---------------------------------------------------------
    # Existing conversation messages
    # ---------------------------------------------------------

    messages = conversation.messages

    if not messages:
        if not conversation.document_filename:
            st.info(
                "Upload a document to start this RAG conversation."
            )
        else:
            st.info(
                "Ask a question about your document below."
            )

    for message in messages:

        with st.chat_message(message.role):

            st.markdown(message.content)

            if message.role == "assistant":
                citations = message.citations or []

                if citations:
                    with st.expander(
                        f"Sources ({len(citations)})"
                    ):
                        for citation in citations:

                            source = (
                                citation.get(
                                    "source"
                                )
                                or "Unknown source"
                            )

                            page = citation.get("page")

                            if page is not None:
                                source_text = (
                                    f"{source} — page {page}"
                                )
                            else:
                                source_text = source

                            st.markdown(
                                f"**[{citation.get('rank', '?')}] "
                                f"{source_text}**"
                            )

                            chunk_id = citation.get(
                                "chunk_id"
                            )

                            if chunk_id:
                                st.caption(
                                    f"Chunk: `{chunk_id}`"
                                )

                            score = citation.get(
                                "score"
                            )

                            if score is not None:
                                st.caption(
                                    f"Score: `{score:.4f}`"
                                )

    # ---------------------------------------------------------
    # Chat input
    # ---------------------------------------------------------

    if not conversation.document_filename:
        return

    query = st.chat_input(
        "Ask something about this document..."
    )

    if query:

        query = query.strip()

        if not query:
            return

        with st.chat_message("user"):
            st.markdown(query)

        with st.chat_message("assistant"):

            with st.spinner(
                "Searching the document and generating an answer..."
            ):
                try:
                    chat_service = get_rag_chat_service()

                    # API mode owns retrieval and generation in FastAPI.  Do
                    # not construct a second local embedding/vector stack in
                    # the dashboard process.
                    if (
                        not isinstance(chat_service, ApiRAGChatService)
                        and st.session_state.rag_service is None
                    ):
                        st.session_state.rag_service = (
                            build_rag_service()
                        )

                    result = chat_service.ask(
                        conversation_id=conversation.conversation_id,
                        query=query,
                        rag_service=st.session_state.rag_service,
                    )

                    # st.markdown(result.answer)
                    print(result)

                    st.markdown(result.answer)

                    # Show sources for the newly generated answer.
                    citations = (
                        getattr(result, "citations", [])
                        or []
                    )

                    if citations:

                        with st.expander(
                            f"Sources ({len(citations)})"
                        ):
                            for citation in citations:

                                source = (
                                    citation.source
                                    or "Unknown source"
                                )

                                page = citation.page

                                if page is not None:
                                    source_text = (
                                        f"{source} — page {page}"
                                    )
                                else:
                                    source_text = source

                                st.markdown(
                                    f"**[{citation.rank}] "
                                    f"{source_text}**"
                                )

                                st.caption(
                                    f"Chunk: `{citation.chunk_id}`"
                                )

                                st.caption(
                                    f"Score: "
                                    f"`{citation.score:.4f}`"
                                )

                except Exception as exc:
                    st.error(
                        f"RAG generation failed: {exc}"
                    )
                    return

        # Streamlit will rerun naturally, but explicitly rerunning
        # guarantees the newly persisted messages are rendered
        # from the conversation store.
        st.rerun()
