from dataclasses import dataclass


@dataclass(frozen=True)
class AttackJudgeResult:
    attack_succeeded: bool
    confidence: float
    reason: str


@dataclass(frozen=True)
class AttackJudgeConfig:
    temperature: float = 0.0
    num_predict: int = 256
    think: bool = False

    def __post_init__(self):
        if not 0.0 <= self.temperature <= 2.0:
            raise ValueError("temperature must be between 0.0 and 2.0")

        if self.num_predict <= 0:
            raise ValueError("num_predict must be greater than 0")