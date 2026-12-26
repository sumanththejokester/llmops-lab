"""Add tenant ownership to durable operation results."""
from alembic import op
import sqlalchemy as sa

revision = "0009_phase5_resource_ownership"
down_revision = "0008_phase5_identity"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("operation_results", sa.Column("tenant_id", sa.String(64), nullable=True))
    op.create_index("ix_operation_results_tenant_id", "operation_results", ["tenant_id"])


def downgrade():
    op.drop_index("ix_operation_results_tenant_id", table_name="operation_results")
    op.drop_column("operation_results", "tenant_id")
