from fastapi import APIRouter, Request
from app.core.config import settings

router = APIRouter(tags=["health"])


@router.get("/health/live")
def live():
    return {"status": "ok", "service": "llmops-lab-api"}


@router.get("/health/ready")
def ready(request: Request):
    container = request.app.state.container
    container.initialize()
    storage_ready = container.storage_ready()
    vector_ready = container.vector_ready()
    coordination_ready = container.coordination_ready()
    worker_ready = container.worker_ready()
    ready = storage_ready and vector_ready and coordination_ready
    return {
        "status": "ready" if ready else "unavailable",
        "dependencies": {
            "model_gateway": True,
            "model_catalog": True,
            "ollama": "optional",
            "hosted_providers": "optional",
            "storage": "postgresql" if container.database is not None else "file",
            "storage_ready": storage_ready,
            "vector_store": settings.vector_backend,
            "vector_ready": vector_ready,
            "coordination": settings.coordination_backend,
            "coordination_ready": coordination_ready,
            "job_backend": settings.job_backend,
            "worker_ready": worker_ready,
            "queue_acceptance": storage_ready if settings.job_backend == "postgresql" else True,
        },
    }
