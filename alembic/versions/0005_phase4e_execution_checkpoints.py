"""Phase 4E durable agent trajectories and case checkpoints."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0005_phase4e_execution_checkpoints"
down_revision = "0004_phase4e_traces_artifacts"
branch_labels = None
depends_on = None
json_type = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade():
    # The repository's pre-4E migrations created alembic_version.version_num
    # as VARCHAR(32).  This revision identifier is longer than that limit, so
    # PostgreSQL must widen the version column before Alembic records 0005.
    # SQLite does not support ALTER COLUMN and its migration tests use the
    # native SQLite implementation, so keep that path unchanged.
    if op.get_bind().dialect.name == "postgresql":
        op.alter_column(
            "alembic_version",
            "version_num",
            existing_type=sa.String(length=32),
            type_=sa.String(length=64),
            existing_nullable=False,
        )
    op.create_table("agent_executions", sa.Column("execution_id", sa.String(64), primary_key=True), sa.Column("job_id", sa.String(64), sa.ForeignKey("jobs.job_id", ondelete="SET NULL")), sa.Column("trace_id", sa.String(64)), sa.Column("input_text", sa.Text(), nullable=False), sa.Column("provider", sa.String(80)), sa.Column("model", sa.String(200)), sa.Column("status", sa.String(32), nullable=False), sa.Column("final_output", sa.Text()), sa.Column("error", sa.Text()), sa.Column("started_at", sa.DateTime(timezone=True), nullable=False), sa.Column("ended_at", sa.DateTime(timezone=True)), sa.Column("metadata", json_type, nullable=False))
    op.create_index("ix_agent_executions_job_id", "agent_executions", ["job_id"])
    op.create_index("ix_agent_executions_trace_id", "agent_executions", ["trace_id"])
    op.create_index("ix_agent_executions_status", "agent_executions", ["status"])
    op.create_table("agent_steps", sa.Column("step_id", sa.Integer(), primary_key=True, autoincrement=True), sa.Column("execution_id", sa.String(64), sa.ForeignKey("agent_executions.execution_id", ondelete="CASCADE"), nullable=False), sa.Column("step_number", sa.Integer(), nullable=False), sa.Column("tool_name", sa.String(128)), sa.Column("tool_arguments", json_type, nullable=False), sa.Column("tool_output", sa.Text()), sa.Column("status", sa.String(32), nullable=False), sa.Column("error", sa.Text()), sa.Column("started_at", sa.DateTime(timezone=True), nullable=False), sa.Column("ended_at", sa.DateTime(timezone=True)), sa.Column("metadata", json_type, nullable=False), sa.UniqueConstraint("execution_id", "step_number", name="uq_agent_step_number"))
    op.create_index("ix_agent_steps_execution", "agent_steps", ["execution_id", "step_number"])
    op.create_table("case_checkpoints", sa.Column("checkpoint_id", sa.Integer(), primary_key=True, autoincrement=True), sa.Column("job_id", sa.String(64), sa.ForeignKey("jobs.job_id", ondelete="CASCADE"), nullable=False), sa.Column("operation_type", sa.String(64), nullable=False), sa.Column("case_id", sa.String(256), nullable=False), sa.Column("identity_fingerprint", sa.String(64), nullable=False), sa.Column("result", json_type, nullable=False), sa.Column("attempt_number", sa.Integer(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.UniqueConstraint("job_id", "operation_type", "case_id", "identity_fingerprint", name="uq_case_checkpoint_identity"))
    op.create_index("ix_case_checkpoint_lookup", "case_checkpoints", ["job_id", "operation_type", "case_id"])


def downgrade():
    op.drop_table("case_checkpoints")
    op.drop_table("agent_steps")
    op.drop_table("agent_executions")
