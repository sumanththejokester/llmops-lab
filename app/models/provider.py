from abc import ABC, abstractmethod

from app.models.result import GenerationResult
from app.models.streaming import GenerationStreamEvent


class ModelProvider(ABC):

    @abstractmethod
    def generate(
        self,
        prompt: str,
        model: str,
        **kwargs,
    ) -> GenerationResult:
        """Generate a response from a model."""
        raise NotImplementedError

    def stream(
        self,
        prompt: str,
        model: str,
        **kwargs,
    ):
        """Yield native provider events when the adapter supports streaming."""
        raise NotImplementedError(
            f"{type(self).__name__} does not support native streaming."
        )
