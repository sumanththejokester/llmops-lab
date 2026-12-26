"""Phase 5 identity, membership, API key and audit records."""
from alembic import op
import sqlalchemy as sa

revision = "0008_phase5_identity"
down_revision = "0007_phase4e_case_results"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("tenants", sa.Column("tenant_id", sa.String(64), primary_key=True), sa.Column("name", sa.String(160), nullable=False), sa.Column("slug", sa.String(80), nullable=False, unique=True), sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_table("users", sa.Column("user_id", sa.String(64), primary_key=True), sa.Column("email", sa.String(320), nullable=False, unique=True), sa.Column("password_hash", sa.String(512), nullable=False), sa.Column("display_name", sa.String(160)), sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("last_login_at", sa.DateTime(timezone=True)))
    op.create_index("ix_users_email", "users", ["email"])
    op.create_table("memberships", sa.Column("membership_id", sa.Integer(), primary_key=True), sa.Column("user_id", sa.String(64), sa.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False), sa.Column("tenant_id", sa.String(64), sa.ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False), sa.Column("role", sa.String(32), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.UniqueConstraint("user_id", "tenant_id", name="uq_membership_user_tenant"))
    op.create_index("ix_memberships_tenant", "memberships", ["tenant_id"])
    op.create_table("api_keys", sa.Column("key_id", sa.String(64), primary_key=True), sa.Column("key_hash", sa.String(128), nullable=False, unique=True), sa.Column("prefix", sa.String(24), nullable=False), sa.Column("user_id", sa.String(64), sa.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False), sa.Column("tenant_id", sa.String(64), sa.ForeignKey("tenants.tenant_id", ondelete="CASCADE"), nullable=False), sa.Column("name", sa.String(160), nullable=False), sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("expires_at", sa.DateTime(timezone=True)), sa.Column("last_used_at", sa.DateTime(timezone=True)))
    op.create_index("ix_api_keys_prefix", "api_keys", ["prefix"])
    op.create_table("revoked_tokens", sa.Column("jti", sa.String(128), primary_key=True), sa.Column("user_id", sa.String(64), sa.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False), sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False), sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_revoked_tokens_expires_at", "revoked_tokens", ["expires_at"])
    op.create_table("audit_events", sa.Column("audit_id", sa.String(64), primary_key=True), sa.Column("actor_user_id", sa.String(64)), sa.Column("tenant_id", sa.String(64)), sa.Column("action", sa.String(128), nullable=False), sa.Column("resource_type", sa.String(80)), sa.Column("resource_id", sa.String(256)), sa.Column("outcome", sa.String(32), nullable=False), sa.Column("correlation_id", sa.String(128)), sa.Column("metadata", sa.JSON(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_audit_events_tenant", "audit_events", ["tenant_id"])
    op.create_index("ix_audit_events_created_at", "audit_events", ["created_at"])


def downgrade():
    op.drop_table("audit_events")
    op.drop_table("revoked_tokens")
    op.drop_table("api_keys")
    op.drop_table("memberships")
    op.drop_table("users")
    op.drop_table("tenants")
