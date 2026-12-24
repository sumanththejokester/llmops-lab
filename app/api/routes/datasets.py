from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import ApplicationContainer, get_container
from app.api.schemas.datasets import DatasetCreate, DatasetListResponse, DatasetResponse
from app.datasets.dataset import Dataset
from app.datasets.models import DatasetExample
from app.datasets.serialization import dataset_hash

router = APIRouter(prefix="/api/v1/datasets", tags=["datasets"])


def _response(dataset: Dataset, include_examples: bool = False) -> DatasetResponse:
    return DatasetResponse(
        name=dataset.name,
        version=dataset.version,
        description=dataset.description,
        metadata=dataset.metadata,
        case_count=dataset.size,
        sha256=dataset_hash(dataset),
        examples=(
            [{"input": item.input, "expected_output": item.expected_output,
              "metadata": item.metadata, "tags": item.tags} for item in dataset.examples]
            if include_examples else None
        ),
    )


@router.get("", response_model=DatasetListResponse)
def list_datasets(container: ApplicationContainer = Depends(get_container)):
    items = []
    for name in container.dataset_registry.list_names():
        for version in container.dataset_registry.list_versions(name):
            items.append(_response(container.dataset_registry.load(name, version)))
    return DatasetListResponse(items=items, total=len(items))


@router.post("", response_model=DatasetResponse, status_code=201)
def create_dataset(payload: DatasetCreate, container: ApplicationContainer = Depends(get_container)):
    registry = container.dataset_registry
    if payload.version in registry.list_versions(payload.name):
        raise HTTPException(status_code=409, detail="Dataset version already exists.")
    dataset = Dataset(
        name=payload.name, version=payload.version, description=payload.description,
        metadata=payload.metadata,
        examples=[DatasetExample(**item.model_dump()) for item in payload.examples],
    )
    return _response(registry.register(dataset) and dataset, include_examples=True)


@router.get("/{dataset_id}/versions")
def list_versions(dataset_id: str, container: ApplicationContainer = Depends(get_container)):
    versions = container.dataset_registry.list_versions(dataset_id)
    if not versions:
        raise HTTPException(status_code=404, detail="Dataset not found.")
    return {"name": dataset_id, "versions": versions, "latest": versions[-1]}


@router.get("/{dataset_id}/versions/{version}", response_model=DatasetResponse)
def get_version(dataset_id: str, version: str, container: ApplicationContainer = Depends(get_container)):
    try:
        return _response(container.dataset_registry.load(dataset_id, version), include_examples=True)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/{dataset_id}", response_model=DatasetResponse)
def get_dataset(dataset_id: str, container: ApplicationContainer = Depends(get_container)):
    try:
        return _response(container.dataset_registry.load(dataset_id), include_examples=True)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
