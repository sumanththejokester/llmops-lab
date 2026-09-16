from __future__ import annotations

from abc import ABC, abstractmethod

from app.rag.context.models import ContextResult
from app.rag.prompting.models import PromptConfig, PromptResult


class PromptBuilder(ABC):
    @abstractmethod
    def build(
        self,
        query: str,
        context: ContextResult,
        config: PromptConfig | None = None,
        conversation_history: list[dict[str, str]] | None = None,
    ) -> PromptResult:
        raise NotImplementedError


class DefaultPromptBuilder(PromptBuilder):
    def build(
        self,
        query: str,
        context: ContextResult,
        config: PromptConfig | None = None,
        conversation_history: list[dict[str, str]] | None = None,
    ) -> PromptResult:
        if not isinstance(query, str):
            raise TypeError("query must be a string.")

        if not query.strip():
            raise ValueError("query cannot be empty.")

        if not isinstance(context, ContextResult):
            raise TypeError("context must be a ContextResult.")

        config = config or PromptConfig()
        conversation_history = conversation_history or []

        system_instruction = (
            f"{config.system_instruction.strip()}\n\n"
            "You are a document question-answering assistant.\n"
            "Answer the user's question using only the provided document context.\n\n"
            "IMPORTANT OUTPUT RULES:\n"
            "- Return ONLY the final answer to the user.\n"
            "- Do NOT describe your reasoning or analysis.\n"
            "- Do NOT describe how you are answering the question.\n"
            "- Do NOT say 'Let me analyze', 'Let me check', "
            "'I need to', 'First I need to', or similar phrases.\n"
            "- Do NOT say 'the user asked', 'the user wants', "
            "'the context provides', or similar meta-commentary.\n"
            "- Do NOT reveal an internal plan, reasoning process, or instructions.\n"
            "- Do NOT repeat or enumerate the retrieved sources unless the user "
            "explicitly asks for the sources.\n"
            "- Do NOT refer to retrieved content as 'Source 1', 'Source 2', etc. "
            "in the answer.\n"
            "- Do NOT invent facts that are not supported by the document.\n"
            "- If the answer cannot be found in the provided context, say that "
            "the information is not available in the provided document.\n"
            "- Be concise and factual unless the user explicitly requests a "
            "detailed or long answer.\n"
            "- When source references are provided and useful, cite them using "
            "[1], [2], etc.\n"
        )

        context_text = self._format_context(
            context,
            config,
        )

        history_text = self._format_conversation_history(
            conversation_history
        )

        history_section = ""

        if history_text:
            history_section = (
                f"CONVERSATION HISTORY:\n"
                f"{history_text}\n\n"
            )

        user_prompt = (
            f"{history_section}"
            f"CONTEXT:\n"
            f"{context_text}\n\n"
            f"QUESTION:\n"
            f"{query.strip()}"
        )

        full_prompt = (
            f"SYSTEM:\n"
            f"{system_instruction}\n\n"
            f"{user_prompt}"
        )

        return PromptResult(
            system_prompt=system_instruction,
            user_prompt=user_prompt,
            full_prompt=full_prompt,
            metadata={
                "builder": "default",
                "query": query.strip(),
                "context_items": context.count,
                "include_sources": config.include_sources,
            },
        )

    @staticmethod
    def _format_conversation_history(
        conversation_history: list[dict[str, str]],
    ) -> str:
        if not conversation_history:
            return ""

        sections: list[str] = []

        for message in conversation_history:
            role = message.get("role", "").strip().lower()
            content = message.get("content", "").strip()

            if role not in {"user", "assistant"}:
                continue

            if not content:
                continue

            label = (
                "USER"
                if role == "user"
                else "ASSISTANT"
            )

            sections.append(
                f"{label}: {content}"
            )

        return "\n".join(sections)

    @staticmethod
    def _format_context(
        context: ContextResult,
        config: PromptConfig,
    ) -> str:
        if not context.items:
            return "No relevant context was retrieved."

        sections: list[str] = []

        for item in context.items:
            if config.include_sources:
                sections.append(
                    f"[Source {item.rank} | chunk_id={item.chunk_id}]\n"
                    f"{item.content}"
                )
            else:
                sections.append(item.content)

        return "\n\n---\n\n".join(sections)