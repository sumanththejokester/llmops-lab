from dataclasses import dataclass
from typing import Any

from app.agent.registry import ToolRegistry
from app.models.gateway import ModelGateway


@dataclass(frozen=True)
class PlannerResponse:
    text: str
    metadata: dict[str, Any]


class AgentPlanner:
    def __init__(
        self,
        gateway: ModelGateway,
        tool_registry: ToolRegistry,
        model: str | None = None,
        provider: str | None = None,
    ):
        self.gateway = gateway
        self.tool_registry = tool_registry
        self.model = model
        self.provider = provider

    def build_prompt(
        self,
        user_input: str,
        history: list[dict[str, Any]] | None = None,
    ) -> str:
        tools = self._tool_descriptions()

        history_text = ""
        if history:
            history_text = "\nConversation history:\n"
            for message in history:
                role = message.get("role", "unknown")
                content = message.get("content", "")
                name = message.get("name")

                if name:
                    history_text += f"{role} ({name}): {content}\n"
                else:
                    history_text += f"{role}: {content}\n"

        return f"""You are an agent controller.

    Your ONLY job is to choose the next action.

    Available tools:
    {tools}

    You MUST follow this output protocol exactly.

    If you need a tool, output ONLY:

    TOOL_CALL {{"tool_name": "<tool name>", "arguments": {{...}}}}

    If you can answer the user without a tool, output ONLY:

    FINAL <answer>

    RULES:
    - Do NOT explain your reasoning.
    - Do NOT output analysis.
    - Do NOT output <think> tags.
    - Do NOT describe what you are going to do.
    - Do NOT write anything before TOOL_CALL or FINAL.
    - Do NOT write anything after the tool-call JSON.
    - Use only tools listed above.
    - TOOL_CALL must contain valid JSON.
    

    User: What is the capital of France?
    Assistant:
    FINAL Paris

    User request:
    {user_input}
    {history_text}

    Now produce exactly ONE action.
    """

    def plan(
        self,
        user_input: str,
        history: list[dict[str, Any]] | None = None,
        **kwargs: Any,
    ) -> PlannerResponse:
        prompt = self.build_prompt(user_input, history)

        model = kwargs.pop("model", self.model)
        provider = kwargs.pop("provider", self.provider)

        parent_run_id = kwargs.pop("_parent_run_id", None)
        parent_trace_id = kwargs.pop("_parent_trace_id", None)
        if hasattr(self.gateway, "generate_with_context"):
            gateway_result = self.gateway.generate_with_context(
                prompt,
                model=model,
                provider=provider,
                _parent_run_id=parent_run_id,
                _parent_trace_id=parent_trace_id,
                **kwargs,
            )
            result = gateway_result.generation
            correlation = {
                "run_id": gateway_result.run_id,
                "trace_id": gateway_result.trace_id,
            }
        else:
            result = self.gateway.generate(
                prompt,
                model=model,
                provider=provider,
                **kwargs,
            )
            correlation = {}

        return PlannerResponse(
            text=result.text,
            metadata={
                "model": result.model,
                "requested_model": model,
                "actual_model": getattr(result, "actual_model", None) or result.model,
                "provider": result.provider,
                "latency_ms": result.latency_ms,
                "finish_reason": getattr(result, "finish_reason", None),
                "usage": getattr(result, "usage", None),
                **correlation,
            },
        )

    def _tool_descriptions(self) -> str:
        if len(self.tool_registry) == 0:
            return "No tools available."

        lines = []

        for name in self.tool_registry.list():
            tool = self.tool_registry.get(name)

            lines.append(f"- {tool.name}: {tool.description}")

            if getattr(tool, "argument_schema", None):
                lines.append(
                    f"  Arguments: {tool.argument_schema}"
                )

        return "\n".join(lines)
