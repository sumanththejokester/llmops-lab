from abc import ABC, abstractmethod

from app.models.result import GenerationResult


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