"""Audit and migrate historical file-backed records without deleting sources.

Typed Chat, RAG Chat and dataset records are restored into their SQL
repositories. Other historical JSON/JSONL families are preserved as controlled
artifact references because their old payloads do not have a lossless typed
repository contract yet.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.chat.models import ChatConversation, ChatMessage
from app.core.config import settings
from app.datasets.serialization import dataset_from_dict
from app.persistence.artifacts import LocalArtifactStore
from app.persistence.database import Database
from app.persistence.models import Base
from app.persistence.repositories import SqlConversationRepository, SqlDatasetRepository, SqlRAGConversationRepository
from app.rag_chat.models import RAGChatConversation


def _family(path: Path, root: Path) -> str:
    relative = path.relative_to(root).as_posix()
    if relative == "data/chat/history.json":
        return "chat_conversations"
    if relative == "data/rag_chats/history.json":
        return "rag_conversations"
    if relative == "data/evaluation/judge_calibration.json":
        return "judge_calibration"
    parent = path.parent.name
    if parent == "datasets" and path.suffix == ".json":
        return "datasets"
    if parent == "runs" and path.suffix == ".jsonl":
        return "benchmarks" if "benchmark" in path.name else "runs"
    if parent == "evaluations" and path.suffix == ".jsonl":
        return "evaluations"
    if parent == "redteam" and path.suffix == ".jsonl":
        return "red_team_results"
    if parent == "regression" and path.suffix == ".json":
        return "regression_results"
    if parent == "agents" and path.suffix == ".json":
        return "agent_trajectories"
    if parent == "uploads":
        return "artifacts"
    return "artifacts"


def discover_sources(root: Path) -> list[tuple[Path, str]]:
    """Return every data source with an explicit migration destination family."""
    data_root = root / "data"
    candidates = sorted(
        path for path in data_root.rglob("*")
        if path.is_file() and "data/artifacts/" not in path.relative_to(root).as_posix()
    ) if data_root.exists() else []
    return [(path, _family(path, root)) for path in candidates]


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _parse_datetime(value: str | None) -> datetime:
    return datetime.fromisoformat(value) if value else datetime.now(timezone.utc)


def _load_chat(path: Path) -> list[ChatConversation]:
    payload = _read_json(path)
    values = payload.values() if isinstance(payload, dict) else payload
    return [ChatConversation(
        conversation_id=item["conversation_id"], title=item.get("title"), model=item.get("model"),
        provider=item.get("provider"), use_auto_routing=bool(item.get("use_auto_routing", False)),
        metadata=item.get("metadata", {}), messages=[ChatMessage(
            role=message["role"], content=message["content"],
            timestamp=_parse_datetime(message.get("timestamp")), metadata=message.get("metadata", {}),
        ) for message in item.get("messages", [])],
    ) for item in values]


def _load_rag(path: Path) -> list[RAGChatConversation]:
    payload = _read_json(path)
    values = payload.get("conversations", payload) if isinstance(payload, dict) else payload
    return [RAGChatConversation.from_dict(item) for item in values]


def audit_sources(root: Path) -> dict:
    """Validate every current historical JSON/JSONL source."""
    records = []
    for path, family in discover_sources(root):
        try:
            if path.suffix == ".jsonl":
                for line in path.read_text(encoding="utf-8").splitlines():
                    if line.strip():
                        json.loads(line)
            elif path.suffix == ".json":
                _read_json(path)
            records.append({"path": path.relative_to(root).as_posix(), "family": family, "status": "supported"})
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
            records.append({"path": path.relative_to(root).as_posix(), "family": family, "status": "conflict", "error": type(exc).__name__})
    return {"total": len(records), "supported": sum(r["status"] == "supported" for r in records), "conflicts": sum(r["status"] == "conflict" for r in records), "records": records}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", default=".", type=Path)
    parser.add_argument("--database-url", default=None)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    root = args.source_root.resolve()
    report = audit_sources(root)
    database = None
    if args.execute:
        database = Database(replace(settings, database_url=args.database_url or settings.database_url))
        Base.metadata.create_all(database.engine)
        chat_repo = SqlConversationRepository(database)
        rag_repo = SqlRAGConversationRepository(database)
        dataset_repo = SqlDatasetRepository(database)
        artifact_store = LocalArtifactStore(root / "data", database=database)
        for path, family in discover_sources(root):
            if family == "chat_conversations":
                for conversation in _load_chat(path):
                    chat_repo.save(conversation)
            elif family == "rag_conversations":
                rag_repo.save_all(_load_rag(path))
            elif family == "datasets":
                try:
                    dataset_repo.register(dataset_from_dict(_read_json(path)))
                except FileExistsError:
                    pass
            else:
                artifact_store.put_bytes(path.read_bytes(), content_type="application/json" if path.suffix == ".json" else "application/jsonl" if path.suffix == ".jsonl" else "application/octet-stream", suffix=path.suffix, owner_type=f"historical_{family}", owner_id=path.relative_to(root).as_posix())
        database.close()
    print(json.dumps({"mode": "execute" if args.execute else "audit", **report}, indent=2))
    return 1 if report["conflicts"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
