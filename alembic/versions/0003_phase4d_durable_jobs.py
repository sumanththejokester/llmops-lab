"""Phase 4D durable jobs, attempts, events, idempotency and workers."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0003_phase4d_durable_jobs"
down_revision = "0002_phase4b_vector_metadata"
branch_labels = None
depends_on = None
json_type = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade():
    op.create_table(
        "jobs",
        sa.Column("job_id", sa.String(64), primary_key=True),
        sa.Column("operation_type", sa.String(64), nullable=False),
        sa.Column("payload_schema_version", sa.Integer(), nullable=False),
        sa.Column("payload", json_type, nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("priority", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("max_attempts", sa.Integer(), nullable=False),
        sa.Column("worker_id", sa.String(128)),
        sa.Column("ownership_token", sa.String(64)),
        sa.Column("ownership_generation", sa.Integer(), nullable=False),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True)),
        sa.Column("cancellation_requested_at", sa.DateTime(timezone=True)),
        sa.Column("progress", sa.Float()),
        sa.Column("progress_metadata", json_type, nullable=False),
        sa.Column("result", json_type),
        sa.Column("result_reference", sa.String(2048)),
        sa.Column("error_classification", sa.String(64)),
        sa.Column("error_message", sa.Text()),
        sa.Column("correlation_id", sa.String(128)),
        sa.CheckConstraint("status IN ('queued','running','retry_waiting','succeeded','failed','cancelled','recovery_required')", name="ck_jobs_status"),
        sa.CheckConstraint("attempt_count >= 0 AND max_attempts > 0", name="ck_jobs_attempts"),
    )
    for name, columns in (
        ("ix_jobs_status", ["status"]),
        ("ix_jobs_created_at", ["created_at"]),
        ("ix_jobs_available_at", ["available_at"]),
        ("ix_jobs_worker_id", ["worker_id"]),
        ("ix_jobs_lease_expires_at", ["lease_expires_at"]),
        ("ix_jobs_correlation_id", ["correlation_id"]),
        ("ix_jobs_claimable", ["status", "available_at", "priority", "created_at"]),
        ("ix_jobs_lease_recovery", ["status", "lease_expires_at"]),
    ):
        op.create_index(name, "jobs", columns)
    op.create_table(
        "job_attempts",
        sa.Column("attempt_id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("job_id", sa.String(64), sa.ForeignKey("jobs.job_id", ondelete="CASCADE"), nullable=False),
        sa.Column("attempt_number", sa.Integer(), nullable=False),
        sa.Column("worker_id", sa.String(128), nullable=False),
        sa.Column("ownership_token", sa.String(64), nullable=False),
        sa.Column("ownership_generation", sa.Integer(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True)),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("error_classification", sa.String(64)),
        sa.Column("error_message", sa.Text()),
        sa.Column("metadata", json_type, nullable=False),
        sa.UniqueConstraint("job_id", "attempt_number", name="uq_job_attempt_number"),
    )
    op.create_index("ix_job_attempts_job", "job_attempts", ["job_id"])
    op.create_table(
        "job_events",
        sa.Column("event_id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("job_id", sa.String(64), sa.ForeignKey("jobs.job_id", ondelete="CASCADE"), nullable=False),
        sa.Column("event_type", sa.String(64), nullable=False),
        sa.Column("payload", json_type, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_job_events_job_event", "job_events", ["job_id", "event_id"])
    op.create_table(
        "job_idempotency",
        sa.Column("scope", sa.String(128), primary_key=True),
        sa.Column("idempotency_key", sa.String(256), primary_key=True),
        sa.Column("fingerprint", sa.String(64), nullable=False),
        sa.Column("job_id", sa.String(64), sa.ForeignKey("jobs.job_id", ondelete="RESTRICT"), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
    )
    op.create_table(
        "job_workers",
        sa.Column("worker_id", sa.String(128), primary_key=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("heartbeat_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("metadata", json_type, nullable=False),
    )
    op.create_index("ix_job_workers_heartbeat_at", "job_workers", ["heartbeat_at"])


def downgrade():
    op.drop_table("job_workers")
    op.drop_table("job_idempotency")
    op.drop_index("ix_job_events_job_event", table_name="job_events")
    op.drop_table("job_events")
    op.drop_index("ix_job_attempts_job", table_name="job_attempts")
    op.drop_table("job_attempts")
    for name in ("ix_jobs_lease_recovery", "ix_jobs_claimable", "ix_jobs_correlation_id", "ix_jobs_lease_expires_at", "ix_jobs_worker_id", "ix_jobs_available_at", "ix_jobs_created_at", "ix_jobs_status"):
        op.drop_index(name, table_name="jobs")
    op.drop_table("jobs")
