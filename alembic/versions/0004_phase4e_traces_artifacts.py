"""Phase 4E durable traces and controlled artifacts."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0004_phase4e_traces_artifacts"
down_revision = "0003_phase4d_durable_jobs"
branch_labels = None
depends_on = None
json_type = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade():
    op.create_table("traces", sa.Column("trace_id", sa.String(64), primary_key=True), sa.Column("run_id", sa.String(64), sa.ForeignKey("runs.run_id", ondelete="SET NULL")), sa.Column("name", sa.String(128), nullable=False), sa.Column("status", sa.String(32), nullable=False), sa.Column("started_at", sa.DateTime(timezone=True), nullable=False), sa.Column("ended_at", sa.DateTime(timezone=True)), sa.Column("duration_ms", sa.Float()), sa.Column("metadata", json_type, nullable=False))
    op.create_index("ix_traces_run_id", "traces", ["run_id"])
    op.create_index("ix_traces_status", "traces", ["status"])
    op.create_index("ix_traces_started_at", "traces", ["started_at"])
    op.create_table("trace_spans", sa.Column("span_id", sa.String(64), primary_key=True), sa.Column("trace_id", sa.String(64), sa.ForeignKey("traces.trace_id", ondelete="CASCADE"), nullable=False), sa.Column("parent_span_id", sa.String(64)), sa.Column("name", sa.String(128), nullable=False), sa.Column("status", sa.String(32), nullable=False), sa.Column("started_at", sa.DateTime(timezone=True), nullable=False), sa.Column("ended_at", sa.DateTime(timezone=True)), sa.Column("duration_ms", sa.Float()), sa.Column("metadata", json_type, nullable=False))
    op.create_index("ix_trace_spans_trace_started", "trace_spans", ["trace_id", "started_at"])
    op.create_table("trace_events", sa.Column("event_id", sa.String(64), primary_key=True), sa.Column("trace_id", sa.String(64), sa.ForeignKey("traces.trace_id", ondelete="CASCADE"), nullable=False), sa.Column("sequence", sa.Integer(), nullable=False), sa.Column("name", sa.String(128), nullable=False), sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False), sa.Column("metadata", json_type, nullable=False), sa.UniqueConstraint("trace_id", "sequence", name="uq_trace_event_sequence"))
    op.create_index("ix_trace_events_trace_order", "trace_events", ["trace_id", "sequence"])
    op.create_table("artifacts", sa.Column("artifact_id", sa.String(64), primary_key=True), sa.Column("relative_path", sa.String(1024), nullable=False, unique=True), sa.Column("content_sha256", sa.String(64), nullable=False), sa.Column("content_type", sa.String(128), nullable=False), sa.Column("size_bytes", sa.Integer(), nullable=False), sa.Column("owner_type", sa.String(64)), sa.Column("owner_id", sa.String(128)), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("metadata", json_type, nullable=False))
    op.create_index("ix_artifacts_content_sha256", "artifacts", ["content_sha256"])
    op.create_index("ix_artifacts_owner_type", "artifacts", ["owner_type"])
    op.create_index("ix_artifacts_owner_id", "artifacts", ["owner_id"])


def downgrade():
    op.drop_table("artifacts")
    op.drop_table("trace_events")
    op.drop_table("trace_spans")
    op.drop_table("traces")
