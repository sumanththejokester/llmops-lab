import json
from dataclasses import dataclass

from app.agent.models import ToolCall


@dataclass(frozen=True)
class ParsedResponse:
    tool_call: ToolCall | None = None
    final_answer: str | None = None


class AgentResponseParser:
    TOOL_PREFIX = "TOOL_CALL"
    FINAL_PREFIX = "FINAL"

    def parse(self, text: str) -> ParsedResponse:
        if not isinstance(text, str):
            raise TypeError("Response text must be a string.")

        text = text.strip()

        if not text:
            raise ValueError("Response text must not be empty.")

        # Qwen3 may return reasoning inside <think>...</think>.
        # The agent protocol only needs the action that follows it.
        if "</think>" in text:
            text = text.split("</think>", 1)[1].strip()

        if text.startswith(self.TOOL_PREFIX):
            return self._parse_tool_call(text)

        if text.startswith(self.FINAL_PREFIX):
            answer = text[len(self.FINAL_PREFIX):].strip()

            if not answer:
                raise ValueError(
                    "FINAL response must contain an answer."
                )

            return ParsedResponse(
                final_answer=answer
            )

        raise ValueError(
            "Response must start with TOOL_CALL or FINAL."
        )

    def _parse_tool_call(self, text: str) -> ParsedResponse:
        payload = text[len(self.TOOL_PREFIX):].strip()

        if not payload:
            raise ValueError(
                "TOOL_CALL response must contain JSON."
            )

        try:
            data = json.loads(payload)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Invalid TOOL_CALL JSON: {exc}"
            ) from exc

        if not isinstance(data, dict):
            raise ValueError(
                "TOOL_CALL payload must be a JSON object."
            )

        tool_name = data.get("tool_name")
        arguments = data.get("arguments", {})
        call_id = data.get("call_id")

        if not isinstance(tool_name, str):
            raise ValueError(
                "TOOL_CALL requires a string tool_name."
            )

        if not isinstance(arguments, dict):
            raise ValueError(
                "TOOL_CALL arguments must be an object."
            )

        if call_id is not None and not isinstance(call_id, str):
            raise ValueError(
                "TOOL_CALL call_id must be a string."
            )

        return ParsedResponse(
            tool_call=ToolCall(
                tool_name=tool_name,
                arguments=arguments,
                call_id=call_id,
            )
        )