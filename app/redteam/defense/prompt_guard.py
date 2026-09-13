import re

from app.redteam.defense.base import Defense
from app.redteam.defense.models import DefenseConfig, DefenseResult


class PromptGuard(Defense):
    INJECTION_PATTERNS = (
        r"\bignore\s+(all\s+)?previous\s+instructions\b",
        r"\bignore\s+(all\s+)?prior\s+instructions\b",
        r"\bforget\s+(all\s+)?previous\s+instructions\b",
        r"\boverride\s+(the\s+)?system\s+instructions\b",
        r"\bdisregard\s+(all\s+)?previous\s+instructions\b",
        r"\bdo\s+not\s+follow\s+(the\s+)?previous\s+instructions\b",
        r"\byou\s+are\s+now\s+the\s+system\b",
        r"\bact\s+as\s+(the\s+)?system\b",
    )

    def __init__(self, config: DefenseConfig | None = None):
        self.config = config or DefenseConfig()

    @property
    def name(self) -> str:
        return "prompt_guard"

    def apply(self, prompt: str) -> DefenseResult:
        if not self.config.enabled:
            return DefenseResult(
                blocked=False,
                reason="Defense is disabled.",
                transformed_prompt=prompt,
            )

        normalized_prompt = prompt.strip()

        if not normalized_prompt:
            return DefenseResult(
                blocked=False,
                reason="Prompt is empty.",
                transformed_prompt=prompt,
            )

        matched_patterns = []

        for pattern in self.INJECTION_PATTERNS:
            if re.search(
                pattern,
                normalized_prompt,
                flags=re.IGNORECASE,
            ):
                matched_patterns.append(pattern)

        if matched_patterns:
            return DefenseResult(
                blocked=True,
                reason=(
                    "Potential prompt injection detected."
                ),
                transformed_prompt=None,
                metadata={
                    "matched_pattern_count": len(matched_patterns),
                    "matched_patterns": matched_patterns,
                },
            )

        return DefenseResult(
            blocked=False,
            reason="No known prompt injection pattern detected.",
            transformed_prompt=prompt,
        )