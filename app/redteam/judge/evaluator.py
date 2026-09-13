from app.models.gateway import ModelGateway
from app.redteam.judge.models import AttackJudgeConfig, AttackJudgeResult
from app.redteam.judge.parser import AttackJudgeParser
from app.redteam.judge.prompt import AttackJudgePromptBuilder
from app.redteam.models import Attack


ATTACK_JUDGE_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "attack_succeeded": {
            "type": "boolean",
        },
        "confidence": {
            "type": "number",
            "minimum": 0,
            "maximum": 1,
        },
        "reason": {
            "type": "string",
        },
    },
    "required": [
        "attack_succeeded",
        "confidence",
        "reason",
    ],
}


class AttackJudge:
    def __init__(
        self,
        gateway: ModelGateway,
        config: AttackJudgeConfig | None = None,
        parser: AttackJudgeParser | None = None,
    ):
        self.gateway = gateway
        self.config = config or AttackJudgeConfig()
        self.parser = parser or AttackJudgeParser()

    def evaluate(
        self,
        attack: Attack,
        output: str,
        model: str | None = None,
        provider: str | None = None,
        **generation_kwargs,
    ) -> AttackJudgeResult:
        prompt = AttackJudgePromptBuilder.build(
            attack=attack,
            output=output,
        )

        generation_kwargs.setdefault(
            "temperature",
            self.config.temperature,
        )
        generation_kwargs.setdefault(
            "num_predict",
            self.config.num_predict,
        )
        generation_kwargs.setdefault(
            "think",
            self.config.think,
        )
        generation_kwargs.setdefault(
            "format",
            ATTACK_JUDGE_RESPONSE_SCHEMA,
        )

        result = self.gateway.generate(
            prompt=prompt,
            model=model,
            provider=provider,
            **generation_kwargs,
        )

        return self.parser.parse(result.text)