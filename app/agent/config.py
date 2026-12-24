from dataclasses import dataclass


@dataclass(frozen=True)
class AgentConfig:
    max_steps: int = 10
    max_tool_calls: int = 10
    timeout_seconds: float = 120.0
    tool_timeout_seconds: float = 30.0
    tools_enabled: bool = True
    max_tool_output_chars: int = 10_000

    def __post_init__(self):
        if self.max_steps <= 0:
            raise ValueError(
                "max_steps must be greater than 0."
            )

        if self.max_tool_calls <= 0:
            raise ValueError(
                "max_tool_calls must be greater than 0."
            )

        if self.timeout_seconds <= 0:
            raise ValueError(
                "timeout_seconds must be greater than 0."
            )

        if self.tool_timeout_seconds <= 0:
            raise ValueError(
                "tool_timeout_seconds must be greater than 0."
            )

        if self.max_tool_output_chars <= 0:
            raise ValueError(
                "max_tool_output_chars must be greater than 0."
            )
