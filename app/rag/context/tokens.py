from __future__ import annotations

from abc import ABC, abstractmethod


class TokenEstimator(ABC):
    @abstractmethod
    def estimate(self, text: str) -> int:
        raise NotImplementedError


class ApproximateTokenEstimator(TokenEstimator):
    """
    Lightweight token-count approximation.

    A common rough estimate for English text is:
        tokens ≈ characters / 4
    """

    def estimate(self, text: str) -> int:
        if not isinstance(text, str):
            raise TypeError("text must be a string.")

        if not text:
            return 0

        return max(1, round(len(text) / 4))