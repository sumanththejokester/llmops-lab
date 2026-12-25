"""Explicit, non-destructive import of supported dataset JSON files."""
from __future__ import annotations

import argparse
import json
from dataclasses import replace
from pathlib import Path

from app.core.config import settings
from app.datasets.serialization import dataset_from_dict
from app.persistence.database import Database
from app.persistence.models import Base
from app.persistence.repositories import SqlDatasetRepository


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", default="data/datasets", type=Path)
    parser.add_argument("--database-url", default=None)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    files = sorted(args.source.glob("*_v*.json")) if args.source.exists() else []
    database = repo = None
    if args.execute:
        database = Database(replace(settings, database_url=args.database_url or settings.database_url))
        Base.metadata.create_all(database.engine)  # migration utility; production uses Alembic
        repo = SqlDatasetRepository(database)
    imported = skipped = conflicts = 0
    for path in files:
        try:
            dataset = dataset_from_dict(json.loads(path.read_text(encoding="utf-8")))
            if args.execute:
                try:
                    repo.register(dataset)
                    imported += 1
                except FileExistsError:
                    skipped += 1
            else:
                imported += 1
        except Exception as exc:
            conflicts += 1
            print(f"Invalid or conflicting source record: {path.name} ({type(exc).__name__})")
    print(f"mode={'execute' if args.execute else 'dry-run'} records={len(files)} imported={imported} skipped={skipped} conflicts={conflicts}")
    if database:
        database.close()
    return 1 if conflicts else 0


if __name__ == "__main__":
    raise SystemExit(main())
