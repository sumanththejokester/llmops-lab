from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
from pathlib import Path, PurePosixPath
import re
from uuid import uuid4
from sqlalchemy import select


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
        candidate = self.path(relative_path)
        candidate.unlink(missing_ok=False)
        if self.database is not None:
            from app.persistence.models import ArtifactRow
            with self.database.session() as session:
                row = session.scalar(select(ArtifactRow).where(ArtifactRow.relative_path == relative_path))
                if row is not None:
                    session.delete(row)

    def metadata(self, artifact_id: str) -> Artifact | None:
        if self.database is None:
            return None
        from app.persistence.models import ArtifactRow
        with self.database.session() as session:
            row = session.get(ArtifactRow, artifact_id)
            if row is None:
                return None
            return Artifact(row.artifact_id, row.relative_path, row.content_sha256, row.content_type, row.size_bytes)

    def reconcile(self, *, owner_type: str | None = None, owner_id: str | None = None, max_items: int = 100) -> dict[str, list[str]]:
        """Report bounded filesystem/metadata drift; never deletes during reconciliation."""
        if self.database is None:
            return {"missing_files": [], "untracked_files": []}
        from app.persistence.models import ArtifactRow
        with self.database.session() as session:
            query = select(ArtifactRow)
            if owner_type is not None:
                query = query.where(ArtifactRow.owner_type == owner_type)
            if owner_id is not None:
                query = query.where(ArtifactRow.owner_id == owner_id)
            rows = session.scalars(query.limit(max_items)).all()
            known = {row.relative_path for row in rows}
            missing = [row.relative_path for row in rows if not self.path(row.relative_path).is_file()]
        tracked_root = self.root / "artifacts"
        untracked = []
        if tracked_root.exists():
            untracked = [path.relative_to(self.root).as_posix() for path in tracked_root.rglob("*") if path.is_file() and path.relative_to(self.root).as_posix() not in known][:max_items]
        return {"missing_files": missing, "untracked_files": untracked}
