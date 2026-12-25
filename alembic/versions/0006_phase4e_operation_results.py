"""Phase 4E normalized operation result envelopes."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision = "0006_phase4e_operation_results"
down_revision = "0005_phase4e_execution_checkpoints"
branch_labels = None
depends_on = None
json_type = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")

def upgrade():
    op.create_table("operation_results", sa.Column("result_id", sa.String(64), primary_key=True), sa.Column("operation_type", sa.String(64), nullable=False), sa.Column("job_id", sa.String(64), sa.ForeignKey("jobs.job_id", ondelete="SET NULL")), sa.Column("status", sa.String(32), nullable=False), sa.Column("dataset_name", sa.String(128)), sa.Column("dataset_version", sa.String(64)), sa.Column("dataset_hash", sa.String(64)), sa.Column("target_provider", sa.String(80)), sa.Column("target_model", sa.String(200)), sa.Column("judge_provider", sa.String(80)), sa.Column("judge_model", sa.String(200)), sa.Column("attacker_provider", sa.String(80)), sa.Column("attacker_model", sa.String(200)), sa.Column("config_fingerprint", sa.String(64)), sa.Column("trace_id", sa.String(64)), sa.Column("metrics", json_type, nullable=False), sa.Column("failure_classification", sa.String(64)), sa.Column("result_json", json_type, nullable=False), sa.Column("started_at", sa.DateTime(timezone=True), nullable=False), sa.Column("ended_at", sa.DateTime(timezone=True)))
    for name, columns in (("ix_operation_results_operation_type", ["operation_type"]), ("ix_operation_results_job_id", ["job_id"]), ("ix_operation_results_status", ["status"]), ("ix_operation_results_config_fingerprint", ["config_fingerprint"]), ("ix_operation_results_trace_id", ["trace_id"]), ("ix_operation_results_started_at", ["started_at"]), ("ix_operation_results_type_started", ["operation_type", "started_at"])): op.create_index(name, "operation_results", columns)

def downgrade():
    op.drop_table("operation_results")
