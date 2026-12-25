"""Phase 4A relational persistence schema."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_phase4a_storage"
down_revision = None
branch_labels = None
depends_on = None
json_type = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")

def upgrade():
    op.create_table("conversations", sa.Column("conversation_id", sa.String(64), primary_key=True), sa.Column("title", sa.String(200), nullable=False), sa.Column("provider", sa.String(80)), sa.Column("model", sa.String(200)), sa.Column("use_auto_routing", sa.Boolean(), nullable=False), sa.Column("metadata", json_type, nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False))
    op.create_table("messages", sa.Column("message_id", sa.String(64), primary_key=True), sa.Column("conversation_id", sa.String(64), sa.ForeignKey("conversations.conversation_id", ondelete="CASCADE"), nullable=False), sa.Column("sequence", sa.Integer(), nullable=False), sa.Column("role", sa.String(20), nullable=False), sa.Column("content", sa.Text(), nullable=False), sa.Column("metadata", json_type, nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.UniqueConstraint("conversation_id", "sequence", name="uq_message_sequence"))
    op.create_index("ix_messages_conversation_sequence", "messages", ["conversation_id", "sequence"])
    op.create_table("rag_conversations", sa.Column("conversation_id", sa.String(64), primary_key=True), sa.Column("title", sa.String(200), nullable=False), sa.Column("document_id", sa.String(128)), sa.Column("document_filename", sa.String(512)), sa.Column("document_path", sa.String(2048)), sa.Column("provider", sa.String(80), nullable=False), sa.Column("model", sa.String(200), nullable=False), sa.Column("metadata", json_type, nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_rag_conversations_updated_at", "rag_conversations", ["updated_at"])
    op.create_table("rag_messages", sa.Column("message_id", sa.String(64), primary_key=True), sa.Column("conversation_id", sa.String(64), sa.ForeignKey("rag_conversations.conversation_id", ondelete="CASCADE"), nullable=False), sa.Column("sequence", sa.Integer(), nullable=False), sa.Column("role", sa.String(20), nullable=False), sa.Column("content", sa.Text(), nullable=False), sa.Column("citations", json_type, nullable=False), sa.Column("metadata", json_type, nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.UniqueConstraint("conversation_id", "sequence", name="uq_rag_message_sequence"))
    op.create_index("ix_rag_messages_conversation_sequence", "rag_messages", ["conversation_id", "sequence"])
    op.create_table("datasets", sa.Column("dataset_id", sa.Integer(), primary_key=True), sa.Column("name", sa.String(64), nullable=False), sa.Column("version", sa.String(32), nullable=False), sa.Column("sha256", sa.String(64), nullable=False), sa.Column("description", sa.Text()), sa.Column("metadata", json_type, nullable=False), sa.UniqueConstraint("name", "version", name="uq_dataset_name_version"))
    op.create_index("ix_datasets_name_version", "datasets", ["name", "version"])
    op.create_table("dataset_cases", sa.Column("case_id", sa.Integer(), primary_key=True), sa.Column("dataset_id", sa.Integer(), sa.ForeignKey("datasets.dataset_id", ondelete="CASCADE"), nullable=False), sa.Column("sequence", sa.Integer(), nullable=False), sa.Column("input", sa.Text(), nullable=False), sa.Column("expected_output", sa.Text()), sa.Column("metadata", json_type, nullable=False), sa.Column("tags", json_type, nullable=False))
    op.create_table("runs", sa.Column("run_id", sa.String(64), primary_key=True), sa.Column("trace_id", sa.String(64), nullable=False), sa.Column("status", sa.String(32), nullable=False), sa.Column("provider", sa.String(80)), sa.Column("requested_model", sa.String(200)), sa.Column("actual_model", sa.String(200)), sa.Column("prompt", sa.Text()), sa.Column("error", sa.Text()), sa.Column("metadata", json_type, nullable=False), sa.Column("started_at", sa.DateTime(timezone=True), nullable=False), sa.Column("ended_at", sa.DateTime(timezone=True)))
    op.create_index("ix_runs_trace_id", "runs", ["trace_id"]); op.create_index("ix_runs_status", "runs", ["status"]); op.create_index("ix_runs_started_at", "runs", ["started_at"]); op.create_index("ix_runs_provider_model", "runs", ["provider", "actual_model"])

def downgrade():
    op.drop_table("runs"); op.drop_table("dataset_cases"); op.drop_table("datasets"); op.drop_table("rag_messages"); op.drop_table("rag_conversations"); op.drop_table("messages"); op.drop_table("conversations")
