from fastapi import APIRouter, Request

router = APIRouter(tags=["health"])


@router.get("/health/live")
def live():
    return {"status": "ok", "service": "llmops-lab-api"}


@router.get("/health/ready")
def ready(request: Request):
    container = request.app.state.container
    container.initialize()
    storage_ready = container.storage_ready()
    return {
        "status": "ready" if storage_ready else "unavailable",
        "dependencies": {
            "model_gateway": True,
            "model_catalog": True,
            "ollama": "optional",
            "hosted_providers": "optional",
            "storage": "postgresql" if container.database is not None else "file",
            "storage_ready": storage_ready,
        },
    }
