from datetime import datetime, timezone

from app.core.config import settings
from app.core.ids import generate_run_id
from app.core.run import RunRecord
from app.core.run_logger import RunLogger
from app.models.ollama_provider import OllamaProvider
from app.models.result import GenerationResult


class ModelGateway:

    def __init__(
        self,
        run_logger: RunLogger | None = None,
    ):
        self.providers = {
            "ollama": OllamaProvider(),
        }

        self.run_logger = run_logger or RunLogger(
            settings.run_log_path
        )

    def generate(
        self,
        prompt: str,
        model: str | None = None,
        provider: str | None = None,
        **kwargs,
    ) -> GenerationResult:

        # Use configured defaults when caller does not
        # explicitly provide model/provider.
        provider = provider or settings.default_provider
        model = model or settings.default_model

        # Validate provider after resolving the default.
        if provider not in self.providers:
            raise ValueError(
                f"Unsupported provider: {provider}"
            )

        started_at = datetime.now(timezone.utc)
        run_id = generate_run_id()

        try:
            result = self.providers[provider].generate(
                prompt=prompt,
                model=model,
                **kwargs,
            )

        except Exception as exc:
            failed_run = RunRecord(
                run_id=run_id,
                started_at=started_at,
                prompt=prompt,
                status="error",
                error=str(exc),
            )

            self.run_logger.log(failed_run)

            raise

        run = RunRecord(
            run_id=run_id,
            started_at=started_at,
            prompt=prompt,
            result=result,
            status="success",
        )

        self.run_logger.log(run)

        return result