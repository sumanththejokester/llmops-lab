from abc import ABC, abstractmethod

from app.redteam.defense.models import DefenseResult


class Defense(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def apply(self, prompt: str) -> DefenseResult:
        raise NotImplementedError