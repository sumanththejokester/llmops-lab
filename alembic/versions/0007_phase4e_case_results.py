"""Phase 4E normalized case-level operation results."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0007_phase4e_case_results"
down_revision = "0006_phase4e_operation_results"
branch_labels = None
depends_on = None
json_type = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade():
    op.create_table(
        "operation_result_cases",
        sa.Column("case_result_id", sa.String(96), primary_key=True),
        sa.Column("result_id", sa.String(64), sa.ForeignKey("operation_results.result_id", ondelete="CASCADE"), nullable=False),
        sa.Column("job_id", sa.String(64), sa.ForeignKey("jobs.job_id", ondelete="SET NULL")),
        sa.Column("operation_type", sa.String(64), nullable=False),
        sa.Column("case_id", sa.String(256), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("attempt_number", sa.Integer(), nullable=False),
        sa.Column("target_provider", sa.String(80)),
        sa.Column("target_model", sa.String(200)),
        sa.Column("judge_provider", sa.String(80)),
        sa.Column("judge_model", sa.String(200)),
        sa.Column("attacker_provider", sa.String(80)),
        sa.Column("attacker_model", sa.String(200)),
        sa.Column("run_id", sa.String(64)),
        sa.Column("trace_id", sa.String(64)),
        sa.Column("metrics", json_type, nullable=False),
        sa.Column("failure_classification", sa.String(64)),
        sa.Column("result_json", json_type, nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("result_id", "case_id", name="uq_operation_result_case"),
    )
    op.create_index("ix_operation_result_cases_result", "operation_result_cases", ["result_id", "case_id"])
    op.create_index("ix_operation_result_cases_job", "operation_result_cases", ["job_id", "operation_type", "case_id"])
    for name, column in (
        ("ix_operation_result_cases_operation_type", "operation_type"),
        ("ix_operation_result_cases_status", "status"),
        ("ix_operation_result_cases_run_id", "run_id"),
        ("ix_operation_result_cases_trace_id", "trace_id"),
    ):
        op.create_index(name, "operation_result_cases", [column])


def downgrade():
    op.drop_table("operation_result_cases")
