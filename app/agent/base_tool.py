from abc import ABC, abstractmethod
from typing import Any


class BaseTool(ABC):
    name: str = ""
    description: str = ""
    argument_schema: dict[str, Any] = {}

    @abstractmethod
    def run(self, arguments: dict[str, Any]) -> Any:
        raise NotImplementedError

    def validate_arguments(self, arguments: dict[str, Any]) -> None:
        if not isinstance(arguments, dict):
            raise TypeError("Tool arguments must be a dictionary.")

    def __call__(self, arguments: dict[str, Any]) -> Any:
        self.validate_arguments(arguments)
        return self.run(arguments)