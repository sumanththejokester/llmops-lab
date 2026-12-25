"""Phase 4B persistent document and chunk manifests."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0002_phase4b_vector_metadata"
down_revision = "0001_phase4a_storage"
branch_labels = None
depends_on = None
json_type = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")

def upgrade():
    op.create_table(
        "rag_documents",
        sa.Column("document_id", sa.String(128), primary_key=True),
        sa.Column("filename", sa.String(512), nullable=False),
        sa.Column("content_type", sa.String(128), nullable=False),
        sa.Column("source_path", sa.String(2048)),
        sa.Column("content_sha256", sa.String(64), nullable=False),
        sa.Column("chunking_hash", sa.String(64), nullable=False),
        sa.Column("embedding_model", sa.String(256), nullable=False),
        sa.Column("embedding_version", sa.String(128), nullable=False),
        sa.Column("embedding_dimensions", sa.Integer(), nullable=False),
        sa.Column("index_status", sa.String(32), nullable=False),
        sa.Column("metadata", json_type, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_rag_documents_content_sha256", "rag_documents", ["content_sha256"])
    op.create_index("ix_rag_documents_index_status", "rag_documents", ["index_status"])
    op.create_table(
        "rag_document_chunks",
        sa.Column("chunk_id", sa.String(256), primary_key=True),
        sa.Column("document_id", sa.String(128), sa.ForeignKey("rag_documents.document_id", ondelete="CASCADE"), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("content_sha256", sa.String(64), nullable=False),
        sa.Column("start_char", sa.Integer()),
        sa.Column("end_char", sa.Integer()),
        sa.Column("embedding_model", sa.String(256), nullable=False),
        sa.Column("embedding_version", sa.String(128), nullable=False),
        sa.Column("embedding_dimensions", sa.Integer(), nullable=False),
        sa.Column("vector_status", sa.String(32), nullable=False),
        sa.Column("metadata", json_type, nullable=False),
        sa.UniqueConstraint("document_id", "chunk_index", name="uq_rag_document_chunk_index"),
    )
    op.create_index("ix_rag_document_chunks_document", "rag_document_chunks", ["document_id"])
    op.create_index("ix_rag_document_chunks_vector_status", "rag_document_chunks", ["vector_status"])
    op.create_index("ix_rag_document_chunks_embedding", "rag_document_chunks", ["embedding_model", "embedding_version", "embedding_dimensions"])

def downgrade():
    op.drop_table("rag_document_chunks")
    op.drop_table("rag_documents")
