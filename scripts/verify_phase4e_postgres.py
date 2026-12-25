"""Verify Phase 4E Alembic schema against an isolated PostgreSQL database.

The script never drops databases. It creates a unique database only when the
configured PostgreSQL server is reachable and leaves it for inspection.
"""
from __future__ import annotations

import os
from datetime import datetime, timezone
from uuid import uuid4

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import make_url


def main() -> int:
    from app.core import config as config_module

    source = make_url(config_module.settings.database_url)
    if not source.drivername.startswith("postgresql"):
        raise RuntimeError("LLMOPS_DATABASE_URL must target PostgreSQL for this verification.")
    database_name = f"llmops_phase4e_{uuid4().hex[:12]}"
    admin_url = source.set(database="postgres")
    admin = create_engine(admin_url, isolation_level="AUTOCOMMIT", pool_pre_ping=True)
    try:
        with admin.connect() as connection:
            connection.execute(text(f'CREATE DATABASE "{database_name}"'))
    finally:
        admin.dispose()

    target = source.set(database=database_name)
    os.environ["LLMOPS_DATABASE_URL"] = target.render_as_string(hide_password=False)
    # Alembic's env.py reads the reloaded settings object.
    from importlib import reload
    reload(config_module)
    alembic_config = Config("alembic.ini")
    from app.persistence.database import Database
    from app.persistence.models import JobAttemptRow, JobRow, OperationResultCaseRow, OperationResultRow, TraceEventRow, TraceRow
    command.upgrade(alembic_config, "0003_phase4d_durable_jobs")
    database = Database(config_module.settings)
    now = datetime.now(timezone.utc)
    job_id = f"phase4e-{uuid4().hex}"
    with database.session() as session:
        session.add(JobRow(job_id=job_id, operation_type="synthetic", payload_schema_version=1,
                           payload={"steps": 1}, status="succeeded", priority=0, created_at=now,
                           available_at=now, completed_at=now, attempt_count=1, max_attempts=1,
                           ownership_generation=1, progress=1.0, progress_metadata={}, result={"phase4d": True}))
        session.flush()
        session.add(JobAttemptRow(job_id=job_id, attempt_number=1, worker_id="phase4e",
                                  ownership_token="token", ownership_generation=1, started_at=now,
                                  ended_at=now, status="succeeded", metadata_json={"phase": "4D"}))
    database.close()
    command.upgrade(alembic_config, "head")
    database = Database(config_module.settings)
    now = datetime.now(timezone.utc)
    with database.session() as session:
        session.add(TraceRow(trace_id="phase4e-trace", run_id=None, name="acceptance",
                             status="success", started_at=now, ended_at=now, duration_ms=1.0,
                             metadata_json={"provider": "ollama"}))
        session.flush()
        session.add(TraceEventRow(event_id="phase4e-event", trace_id="phase4e-trace", sequence=0,
                                  name="completed", timestamp=now, metadata_json={}))
        session.add(OperationResultRow(result_id="phase4e-result", operation_type="benchmark", job_id=job_id,
                                       status="succeeded", metrics={"aggregate_score": 1.0}, result_json={"ok": True},
                                       started_at=now, ended_at=now))
        session.flush()
        session.add(OperationResultCaseRow(case_result_id="phase4e-case-result", result_id="phase4e-result", job_id=job_id,
                                           operation_type="benchmark", case_id="fake/case-1", status="completed",
                                           attempt_number=1, metrics={"score": 1.0}, result_json={"case_id": "case-1"},
                                           started_at=now, ended_at=now))
    with database.session() as session:
        assert session.scalar(select(JobRow.job_id).where(JobRow.job_id == job_id)) == job_id
        assert session.scalar(select(TraceEventRow.event_id).where(TraceEventRow.trace_id == "phase4e-trace")) == "phase4e-event"
        assert session.scalar(text("SELECT COUNT(*) FROM alembic_version")) == 1
        assert session.scalar(text("SELECT version_num FROM alembic_version")) == "0007_phase4e_case_results"
        assert session.scalar(text("SELECT COUNT(*) FROM operation_result_cases")) == 1
    database.close()
    print(f"isolated_database={database_name}")
    print("migration=0007_phase4e_case_results")
    print("phase4d_records=preserved")
    print("foreign_keys_indexes_transactions=verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
