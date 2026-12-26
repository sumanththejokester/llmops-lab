from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError

from app.api.dependencies import ApplicationContainer
from app.api.errors import (
    ApiError,
    api_error_handler,
    http_error_handler,
    provider_error_handler,
    unexpected_error_handler,
    validation_error_handler,
)
from app.api.jobs import IdempotencyStore, JobManager
from app.api.durable_jobs import DurableJobManager
from app.core.config import settings
from app.api.middleware import correlation_middleware
from app.api.routes import (
    agents,
    auth,
    chat,
    datasets,
    evaluations,
    health,
    jobs,
    models,
    observability,
    rag,
    routing,
    operations,
    results,
    metrics,
)
from app.models.errors import ProviderError
from starlette.exceptions import HTTPException as StarletteHTTPException
from app.security.auth import require_authenticated
from app.observability.otel import configure as configure_otel


def create_app(container: ApplicationContainer | None = None) -> FastAPI:
    app_container = container or ApplicationContainer()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.container = app_container
        app.state.container.initialize()
        if settings.job_backend == "postgresql":
            app.state.jobs = DurableJobManager(app.state.container.database, worker_id="api")
            app.state.idempotency = None
        else:
            app.state.jobs = JobManager()
            app.state.idempotency = IdempotencyStore()
        app.state.agent_runs = {}
        yield
        app.state.jobs.shutdown()
        app.state.container.close()

    app = FastAPI(
        title="LLMOps Lab API",
        description=(
            "Local-first, provider-neutral LLM operations API. "
            "All generation remains behind ModelGateway."
        ),
        version="3.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )
    app.state.container = app_container
    configure_otel()
    app.state.jobs = None
    app.middleware("http")(correlation_middleware)
    app.add_middleware(CORSMiddleware, allow_origins=[item.strip() for item in settings.cors_allowed_origins.split(",") if item.strip()], allow_credentials=True, allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"], allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-Request-ID"])

    app.add_exception_handler(ApiError, api_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_error_handler)
    app.add_exception_handler(ProviderError, provider_error_handler)
    app.add_exception_handler(Exception, unexpected_error_handler)

    app.include_router(health.router)
    app.include_router(auth.router)
    protected = {"dependencies": [Depends(require_authenticated)]}
    app.include_router(models.router, **protected)
    app.include_router(routing.router, **protected)
    app.include_router(operations.router, **protected)
    app.include_router(chat.router, **protected)
    app.include_router(datasets.router, **protected)
    app.include_router(agents.router, **protected)
    app.include_router(evaluations.router, **protected)
    app.include_router(rag.router, **protected)
    app.include_router(jobs.router, **protected)
    app.include_router(observability.router, **protected)
    app.include_router(results.router, **protected)
    app.include_router(metrics.router)

    return app


app = create_app()
