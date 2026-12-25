from contextlib import asynccontextmanager

from fastapi import FastAPI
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
)
from app.models.errors import ProviderError
from starlette.exceptions import HTTPException as StarletteHTTPException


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
    app.state.jobs = None
    app.middleware("http")(correlation_middleware)

    app.add_exception_handler(ApiError, api_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_error_handler)
    app.add_exception_handler(ProviderError, provider_error_handler)
    app.add_exception_handler(Exception, unexpected_error_handler)

    app.include_router(health.router)
    app.include_router(models.router)
    app.include_router(routing.router)
    app.include_router(operations.router)
    app.include_router(chat.router)
    app.include_router(datasets.router)
    app.include_router(agents.router)
    app.include_router(evaluations.router)
    app.include_router(rag.router)
    app.include_router(jobs.router)
    app.include_router(observability.router)
    app.include_router(results.router)

    return app


app = create_app()
