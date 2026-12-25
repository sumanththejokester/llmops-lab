import json
import os
from pathlib import Path

import streamlit as st

from app.agent.factory import build_agent_runtime
from app.chat.models import ChatConversation, ChatMessage
from app.chat.service import ChatService
from app.models.router_service import ModelRouter
from app.dashboard.routing_data import build_default_registry
from app.models.factory import build_model_gateway
from app.dashboard.api_client import ApiChatService


def get_chat_history_path() -> Path:
    """Return the path used to persist chat conversations."""
    history_dir = Path("data/chat")
    history_dir.mkdir(parents=True, exist_ok=True)
    return history_dir / "history.json"


def persist_chat_history() -> None:
    """Persist the current in-memory chat service to disk."""
    service = st.session_state.get("chat_service")
    if service is None:
        return

    payload = {
        conversation.conversation_id: {
            "conversation_id": conversation.conversation_id,
            "title": conversation.title or "New Chat",
            "model": conversation.model,
            "provider": conversation.provider,
            "use_auto_routing": conversation.use_auto_routing,
            "messages": [
                {
                    "role": message.role,
                    "content": message.content,
                    "timestamp": message.timestamp.isoformat(),
                    "metadata": message.metadata,
                }
                for message in conversation.messages
            ],
        }
        for conversation in service.list_conversations()
    }

    history_path = get_chat_history_path()
    history_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def load_chat_history() -> None:
    """Restore saved conversations into the current chat service."""
    service = st.session_state.get("chat_service")
    if service is None:
        return

    history_path = get_chat_history_path()
    if not history_path.exists():
        return

    try:
        data = json.loads(history_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return

    if not isinstance(data, dict):
        return

    for conversation_id, payload in data.items():
        if not isinstance(payload, dict):
            continue

        conversation = ChatConversation(
            conversation_id=payload.get("conversation_id", conversation_id),
            title=payload.get("title") or "New Chat",
            model=payload.get("model"),
            provider=payload.get("provider"),
            use_auto_routing=bool(payload.get("use_auto_routing", False)),
        )

        for message_data in payload.get("messages", []):
            if not isinstance(message_data, dict):
                continue

            message = ChatMessage(
                role=message_data.get("role", "user"),
                content=message_data.get("content", ""),
                metadata=message_data.get("metadata", {}) or {},
            )
            conversation.messages.append(message)

        service.restore_conversation(conversation)

    if service.list_conversations():
        st.session_state.chat_conversation_id = (
            service.list_conversations()[-1].conversation_id
        )


def build_chat_service() -> ChatService:
    """Create the ChatService with the application's model router."""

    registry = build_default_registry()
    router = ModelRouter(registry)

    gateway = build_model_gateway(
        router=router,
    )

    agent_runtime = build_agent_runtime(gateway)

    return ChatService(
        gateway=gateway,
        agent_runtime=agent_runtime,
    )


def initialize_chat_state() -> None:
    """Initialize Streamlit state required by the Chat UI."""

    if "chat_service" not in st.session_state:
        mode = os.getenv("LLMOPS_DASHBOARD_MODE", os.getenv("LLMOPS_EXECUTION_MODE", "embedded")).strip().lower()
        if mode == "api":
            st.session_state.chat_service = ApiChatService()
        elif mode == "embedded":
            st.session_state.chat_service = build_chat_service()
            load_chat_history()
        else:
            raise RuntimeError("LLMOPS_EXECUTION_MODE must be 'embedded' or 'api'.")

    if "chat_conversation_id" not in st.session_state:
        st.session_state.chat_conversation_id = None

    if "chat_model_selection" not in st.session_state:
        st.session_state.chat_model_selection = "Auto"

    if "chat_messages_rendered" not in st.session_state:
        st.session_state.chat_messages_rendered = []


def get_available_models() -> list[str]:
    """Return models currently registered in the routing registry."""

    if isinstance(st.session_state.get("chat_service"), ApiChatService):
        data = st.session_state.chat_service._request("GET", "/api/v1/models")
        return sorted(f"{item['provider']}/{item['model']}" for item in data["items"] if item.get("enabled"))
    registry = build_default_registry()

    routes = registry.list(
        enabled_only=True,
    )

    models = [
        f"{route.provider}/{route.model}"
        for route in routes
    ]

    return sorted(models)


def create_or_reset_conversation(
    selection: str,
) -> None:
    """Create a new conversation for the selected model."""

    service = st.session_state.chat_service

    if selection == "Auto":
        conversation = service.create_conversation(
            use_auto_routing=True,
            title="New Chat",
        )
    else:
        provider, model = selection.split(
            "/",
            1,
        )

        conversation = service.create_conversation(
            model=model,
            provider=provider,
            title="New Chat",
        )

    st.session_state.chat_conversation_id = (
        conversation.conversation_id
    )
    st.session_state.chat_model_selection = selection
    st.session_state.chat_messages_rendered = []
    persist_chat_history()


def apply_selection_to_conversation(selection: str) -> None:
    """Update the current conversation without discarding its history."""
    if selection == "Auto":
        st.session_state.chat_model_selection = "Auto"
        conversation_id = st.session_state.get("chat_conversation_id")
        if conversation_id is None:
            create_or_reset_conversation(selection)
            return

        conversation = st.session_state.chat_service.get_conversation(
            conversation_id,
        )
        conversation.use_auto_routing = True
        conversation.model = None
        conversation.provider = None
        persist_chat_history()
        return

    if "/" not in selection:
        return

    provider, model = selection.split("/", 1)
    conversation_id = st.session_state.get("chat_conversation_id")
    if conversation_id is None:
        create_or_reset_conversation(selection)
        return

    conversation = st.session_state.chat_service.get_conversation(
        conversation_id,
    )
    conversation.use_auto_routing = False
    conversation.model = model
    conversation.provider = provider
    st.session_state.chat_model_selection = selection
    persist_chat_history()


def delete_selected_chat(
    conversation_id: str,
) -> None:
    """Delete a saved conversation and select a fallback thread."""
    service = st.session_state.chat_service
    if isinstance(service, ApiChatService):
        service.delete_conversation(conversation_id)
        remaining = service.list_conversations()
        st.session_state.chat_conversation_id = remaining[-1].conversation_id if remaining else None
        st.session_state.chat_model_selection = "Auto"
        return
    try:
        service.get_conversation(conversation_id)
    except KeyError:
        return

    service.delete_conversation(conversation_id)
    persist_chat_history()

    remaining = service.list_conversations()
    if remaining:
        st.session_state.chat_conversation_id = remaining[-1].conversation_id
        st.session_state.chat_model_selection = (
            "Auto"
            if remaining[-1].use_auto_routing
            else f"{remaining[-1].provider}/{remaining[-1].model}"
        )
    else:
        st.session_state.chat_conversation_id = None
        st.session_state.chat_model_selection = "Auto"


def rename_selected_chat(
    conversation_id: str,
    title: str,
) -> None:
    """Rename a saved conversation."""
    service = st.session_state.chat_service
    conversation = service.get_conversation(conversation_id)
    conversation.title = " ".join((title or "").strip().split())[:40] or "New Chat"
    persist_chat_history()


@st.dialog("Rename chat")
def rename_chat_dialog(conversation_id: str) -> None:
    """Show a focused dialog for renaming a conversation."""
    service = st.session_state.chat_service

    try:
        conversation = service.get_conversation(conversation_id)
    except KeyError:
        st.session_state.chat_rename_id = None
        return

    rename_value = st.text_input(
        "Chat name",
        value=conversation.title or "New Chat",
        key="chat_rename_input",
        max_chars=40,
    )

    save_col, cancel_col = st.columns(2)

    with save_col:
        if st.button(
            "Save",
            key="dialog_save_chat_rename",
            type="primary",
            width="stretch",
        ):
            rename_selected_chat(conversation_id, rename_value)
            st.session_state.chat_rename_id = None
            st.session_state.pop("chat_rename_input", None)
            st.rerun()

    with cancel_col:
        if st.button(
            "Cancel",
            key="dialog_cancel_chat_rename",
            width="stretch",
        ):
            st.session_state.chat_rename_id = None
            st.session_state.pop("chat_rename_input", None)
            st.rerun()


def render_chat() -> None:
    """Render the user-facing Chat UI."""

    initialize_chat_state()

    available_models = get_available_models()

    model_options = [
        "Auto",
        *available_models,
    ]

    current_selection = st.session_state.chat_model_selection

    if current_selection not in model_options:
        current_selection = "Auto"
        st.session_state.chat_model_selection = current_selection

    # Main-page New Chat button removed; all chat creation stays in sidebar.

    if st.session_state.chat_conversation_id is None:
        create_or_reset_conversation(current_selection)

    conversation_id = st.session_state.chat_conversation_id
    service = st.session_state.chat_service
    conversation = service.get_conversation(
        conversation_id,
    )

    # The conversation title is the primary heading. This keeps the chat
    # screen focused on the actual thread instead of showing a generic
    # "Chat" title.
    st.title(conversation.title or "New Chat")

    model_select_col, spacer_col = st.columns([1.5, 4])

    with model_select_col:
        selection = st.selectbox(
            "Model",
            model_options,
            index=model_options.index(
                st.session_state.chat_model_selection
            ),
            help=(
                "Auto uses the Model Router. "
                "Selecting a specific route sends requests "
                "directly to that model."
            ),
        )

    if selection != st.session_state.chat_model_selection:
        st.session_state.chat_model_selection = selection
        apply_selection_to_conversation(selection)

        # Refresh the conversation reference after changing its model mode.
        conversation = service.get_conversation(
            conversation_id,
        )

    with st.sidebar:
        st.subheader("Recent Chats")

        st.markdown(
            """
            <style>
            [data-testid="stSidebar"] {
                background: #1f2430;
                border-right: 1px solid rgba(255,255,255,0.08);
            }
            .chat-shell {
                padding: 0 0.15rem 0.25rem 0.15rem;
            }

            /* Compact spacing: the sidebar should feel like a chat navigator,
               not a vertically stretched form. */
            [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
                gap: 0.45rem;
            }

            .new-chat-pill {
                margin: 0.1rem 0 0.45rem 0;
            }

            .new-chat-pill button {
                width: 100%;
                min-height: 42px;
                border-radius: 10px;
                border: 1px solid rgba(255,255,255,0.14);
                background: rgba(255,255,255,0.045);
                color: #f4f6f8 !important;
                font-weight: 650;
                font-size: 0.92rem;
                padding: 0.55rem 0.8rem;
                box-shadow: none;
                transition: background 0.18s ease, border-color 0.18s ease;
            }

            .new-chat-pill button:hover {
                background: rgba(255,255,255,0.085);
                border-color: rgba(255,255,255,0.22);
            }

            .chat-search {
                margin: 0.15rem 0 0.35rem 0;
            }

            /* Main conversation title: clean hierarchy above the model picker. */
            .main .block-container h1 {
                margin-bottom: 0.35rem;
                letter-spacing: -0.025em;
            }
            .chat-search input {
                background: rgba(255,255,255,0.04);
                border: 1px solid rgba(255,255,255,0.08);
                border-radius: 10px;
                color: #f3f5f7;
                padding: 0.65rem 0.75rem;
            }
            .chat-row {
                display: flex;
                align-items: center;
                gap: 0.2rem;
                margin: 0.12rem 0;
            }
            .chat-row .chat-main {
                flex: 1 1 auto;
            }
            .chat-row .chat-main button {
                width: 100%;
                min-height: 42px;
                border-radius: 10px;
                border: 1px solid transparent;
                background: transparent;
                color: #e8edf2;
                padding: 0.52rem 0.65rem;
                text-align: left;
                font-size: 0.86rem;
                box-shadow: none;
                transition: background 0.16s ease, border-color 0.16s ease;
            }
            .chat-row .chat-main button:hover {
                background: rgba(255,255,255,0.055);
                border-color: rgba(255,255,255,0.08);
            }
            /* Active conversation — reliable green outline.
               The row gets a unique Streamlit container key, so this does
               not depend on Streamlit's theme-specific primary button CSS. */
            [class*="st-key-chat-row-active-"] .chat-main button,
            [class*="st-key-chat-row-active-"] [data-testid="stBaseButton-secondary"],
            [class*="st-key-chat-row-active-"] [data-testid="baseButton-secondary"] {
                background: transparent !important;
                background-color: transparent !important;
                background-image: none !important;
                border: 1px solid #45d683 !important;
                box-shadow: inset 0 0 0 1px rgba(69, 214, 131, 0.12) !important;
                color: #eafcf2 !important;
            }

            [class*="st-key-chat-row-active-"] .chat-main button:hover,
            [class*="st-key-chat-row-active-"] [data-testid="stBaseButton-secondary"]:hover,
            [class*="st-key-chat-row-active-"] [data-testid="baseButton-secondary"]:hover {
                background: rgba(69, 214, 131, 0.07) !important;
                background-color: rgba(69, 214, 131, 0.07) !important;
                border-color: #45d683 !important;
            }
            .chat-row .chat-main button[data-testid="baseButton-secondary"] {
                background: rgba(255,255,255,0.02) !important;
                border-color: rgba(255,255,255,0.08) !important;
                color: #f4f6f8 !important;
            }
            .chat-row .chat-main button[data-testid="baseButton-secondary"]:hover {
                background: rgba(255,255,255,0.06) !important;
                border-color: rgba(255,255,255,0.08) !important;
            }
            .chat-row button[data-testid="baseButton-tertiary"] {
                background: rgba(255,255,255,0.04) !important;
                border: 1px solid rgba(255,255,255,0.08) !important;
                color: #dfe7ef !important;
                font-size: 1.1rem !important;
            }
            .chat-row button[data-testid="baseButton-tertiary"]:hover {
                background: rgba(255,255,255,0.08) !important;
                border-color: rgba(255,255,255,0.15) !important;
                color: #fff !important;
            }
            .chat-row button[data-testid="baseButton-tertiary"] {
                min-height: 36px;
                width: 36px;
                padding: 0 !important;
                border-radius: 8px;
                background: transparent !important;
                border: 1px solid transparent !important;
                color: #8f9aa6 !important;
                box-shadow: none !important;
            }

            .chat-row button[data-testid="baseButton-tertiary"]:hover {
                background: rgba(255,255,255,0.07) !important;
                border-color: rgba(255,255,255,0.10) !important;
                color: #f3f5f7 !important;
            }

            /* Delete remains the only destructive action. */
            .chat-row [data-testid="stButton"]:last-child button:hover {
                background: rgba(255, 89, 89, 0.10) !important;
                border-color: rgba(255, 89, 89, 0.28) !important;
                color: #ff6b6b !important;
            }

            [data-testid="stDialog"] [data-testid="stTextInput"] input {
                border-radius: 9px;
            }

            [data-testid="stDialog"] [data-testid="stButton"] button {
                border-radius: 9px;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("<div class='chat-shell'>", unsafe_allow_html=True)

        st.markdown("<div class='new-chat-pill'>", unsafe_allow_html=True)
        if st.button(":material/add: New Chat", key="sidebar_new_chat", width="stretch"):
            st.session_state.chat_model_selection = st.session_state.get(
                "chat_model_selection",
                "Auto",
            )
            create_or_reset_conversation(st.session_state.chat_model_selection)
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<div class='chat-search'>", unsafe_allow_html=True)
        search_term = st.text_input(
            "Search chats",
            value=st.session_state.get("chat_search_query", ""),
            key="chat_search_query",
            placeholder="Search chats",
            label_visibility="collapsed",
        )
        st.markdown("</div>", unsafe_allow_html=True)

        recent_conversations = list(reversed(service.list_conversations()))
        filtered = []
        if search_term:
            term = search_term.strip().lower()
            filtered = [
                conversation
                for conversation in recent_conversations
                if term in (conversation.title or "").lower()
            ]
        else:
            filtered = recent_conversations

        if filtered:
            for conversation in filtered:
                label = conversation.title or (
                    "Auto"
                    if conversation.use_auto_routing
                    else f"{conversation.provider}/{conversation.model}"
                )

                is_current = (
                    conversation.conversation_id
                    == st.session_state.chat_conversation_id
                )

                # Give the row a deterministic CSS hook. This avoids
                # Streamlit's primary-button theme entirely.
                with st.container(
                    key=(
                        f"chat-row-active-{conversation.conversation_id}"
                        if is_current
                        else f"chat-row-{conversation.conversation_id}"
                    )
                ):
                    main_col, rename_col, delete_col = st.columns([5.5, 1, 1])

                    with main_col:
                        if st.button(
                            label,
                            key=f"chat-history-{conversation.conversation_id}",
                            width="stretch",
                            type="secondary",
                        ):
                            st.session_state.chat_conversation_id = (
                                conversation.conversation_id
                            )
                            st.session_state.chat_model_selection = (
                                "Auto"
                                if conversation.use_auto_routing
                                else f"{conversation.provider}/{conversation.model}"
                            )
                            st.rerun()

                    with rename_col:
                        if st.button(
                            ":material/edit:",
                            key=f"rename-{conversation.conversation_id}",
                            help="Rename chat",
                            width="stretch",
                            type="tertiary",
                        ):
                            st.session_state.chat_rename_id = conversation.conversation_id
                            rename_chat_dialog(conversation.conversation_id)

                    with delete_col:
                        if st.button(
                            ":material/delete:",
                            key=f"delete-{conversation.conversation_id}",
                            help="Delete chat",
                            width="stretch",
                            type="tertiary",
                        ):
                            delete_selected_chat(conversation.conversation_id)
                            st.rerun()

        else:
            st.caption("No matching chats yet.")

        st.markdown("</div>", unsafe_allow_html=True)

    for message in conversation.messages:
        if message.role not in {
            "user",
            "assistant",
        }:
            continue

        with st.chat_message(message.role):
            st.markdown(message.content)

    prompt = st.chat_input(
        "Send a message...",
    )

    if prompt:
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Generating response..."):
                try:
                    response = service.send_message(
                        conversation_id,
                        prompt,
                        temperature=0.0,
                        num_predict=2048,
                        think=False,
                        use_agent=True,
                    )

                    st.markdown(
                        response.message.content
                    )

                    st.session_state.chat_messages_rendered.append(
                        response.message.content
                    )

                    persist_chat_history()

                    st.caption(
                        f"Model: `{response.provider}/{response.model}`"
                    )

                    if response.routing_reason:
                        st.caption(
                            f"Routing: {response.routing_reason}"
                        )

                except Exception as exc:
                    st.error(
                        f"Chat generation failed: {exc}"
                    )


