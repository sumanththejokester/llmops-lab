from dataclasses import dataclass


@dataclass(frozen=True)
class JudgeConfig:
    temperature: float = 0.0
    num_predict: int = 512
    think: bool = False