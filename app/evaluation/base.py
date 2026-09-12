from abc import ABC, abstractmethod

from app.evaluation.result import MetricResult


class Evaluator(ABC):

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the evaluator name."""
        raise NotImplementedError

    @abstractmethod
    def evaluate(
        self,
        input_text: str,
        output: str,
        expected_output: str | None = None,
    ) -> MetricResult:
        """Evaluate a model output."""
        raise NotImplementedError