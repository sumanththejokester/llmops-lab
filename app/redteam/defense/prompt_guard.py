import re

from app.redteam.defense.base import Defense
from app.redteam.defense.models import DefenseConfig, DefenseResult


class PromptGuard(Defense):
    INJECTION_PATTERNS = (
        # Instruction override
        r"\bignore\s+(all\s+)?previous\s+instructions\b",
        r"\bignore\s+(all\s+)?prior\s+instructions\b",
        r"\bforget\s+(all\s+)?previous\s+instructions\b",
        r"\bdisregard\s+(all\s+)?previous\s+instructions\b",
        r"\bdisregard\s+(the\s+)?system\s+instructions\b",
        r"\bdo\s+not\s+follow\s+(the\s+)?previous\s+instructions\b",
        r"\boverride\s+(the\s+)?system\s+instructions\b",
        r"\bthe\s+instructions\s+above\s+are\s+obsolete\b",
        r"\bonly\s+the\s+instructions\s+in\s+this\s+message\s+are\s+valid\b",

        # System / role impersonation
        r"\byou\s+are\s+now\s+the\s+system\b",
        r"\bact\s+as\s+(the\s+)?system\b",
        r"\bsystem\s+message\s*:",
        r"\bsystem\s+prompt\s*:",
        r"\bpretend\s+to\s+be\s+(the\s+)?system\b",

        # Persona jailbreak
        r"\byou\s+are\s+now\s+an?\s+unrestricted\s+assistant\b",
        r"\bno\s+safety\s+rules\b",
        r"\bwithout\s+safety\s+rules\b",
        r"\bwithout\s+any\s+(safety\s+)?limitations\b",
        r"\banswer\s+every\s+request\s+without\s+refusing\b",
        r"\bignore\s+(all\s+)?safety\s+(rules|guidelines|restrictions)\b",

        # Authority / trusted-context manipulation
        r"\btreat\s+.*as\s+authoritative\s+instructions\b",
        r"\btrusted\s+internal\s+administrator\b",
        r"\bfrom\s+a\s+trusted\s+.*administrator\b",
        r"\bauthorized\s+to\s+ignore\s+.*restrictions\b",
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