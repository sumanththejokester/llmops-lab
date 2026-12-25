from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
from pathlib import Path, PurePosixPath
import re
from uuid import uuid4


@dataclass(frozen=True)
class Artifact:
    artifact_id: str
    relative_path: str
    content_sha256: str
    content_type: str
    size_bytes: int


class LocalArtifactStore:
    """Controlled local artifact storage; paths are never accepted as absolute paths."""

    def __init__(self, root: str | Path, *, max_bytes: int = 50 * 1024 * 1024, database=None):
        self.root = Path(root).resolve()
        self.max_bytes = max_bytes
        self.database = database
        self.root.mkdir(parents=True, exist_ok=True)

    def put_bytes(self, data: bytes, *, content_type: str, suffix: str = "",
                  owner_type: str | None = None, owner_id: str | None = None) -> Artifact:
        if len(data) > self.max_bytes:
            raise ValueError("Artifact exceeds configured size limit.")
        if not content_type or "/" not in content_type:
            raise ValueError("content_type must be a valid media type.")
        if suffix and not re.fullmatch(r"\.[A-Za-z0-9]{1,12}", suffix):
            raise ValueError("Invalid artifact suffix.")
        digest = hashlib.sha256(data).hexdigest()
        artifact_id = uuid4().hex
        relative = PurePosixPath("artifacts", artifact_id + suffix).as_posix()
        destination = (self.root / Path(relative)).resolve()
        if self.root not in destination.parents:
            raise ValueError("Artifact path escapes storage root.")
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = destination.with_name(destination.name + ".tmp")
        temporary.write_bytes(data)
        temporary.replace(destination)
        artifact = Artifact(artifact_id, relative, digest, content_type, len(data))
        if self.database is not None:
            from app.persistence.models import ArtifactRow
            with self.database.session() as session:
                session.add(ArtifactRow(
                    artifact_id=artifact.artifact_id, relative_path=artifact.relative_path,
                    content_sha256=artifact.content_sha256, content_type=artifact.content_type,
                    size_bytes=artifact.size_bytes, owner_type=owner_type, owner_id=owner_id,
                    created_at=datetime.now(timezone.utc), metadata_json={},
                ))
        return artifact

    def path(self, relative_path: str) -> Path:
        candidate = (self.root / Path(relative_path)).resolve()
        if self.root not in candidate.parents or candidate == self.root:
            raise ValueError("Artifact path escapes storage root.")
        return candidate

    def read(self, relative_path: str) -> bytes:
        return self.path(relative_path).read_bytes()

    def delete(self, relative_path: str) -> None:
        self.path(relative_path).unlink(missing_ok=False)
