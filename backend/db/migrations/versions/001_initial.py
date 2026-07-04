"""Initial schema — all tables

Revision ID: 001_initial
Revises:
Create Date: 2024-01-01 00:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID

# revision identifiers, used by Alembic.
revision: str = "001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create enum types robustly
    bind = op.get_bind()
    
    if not bind.execute(sa.text("SELECT 1 FROM pg_type WHERE typname = 'user_role'")).fetchone():
        sa.Enum("ADMIN", "USER", name="user_role").create(bind)
        
    if not bind.execute(sa.text("SELECT 1 FROM pg_type WHERE typname = 'document_status'")).fetchone():
        sa.Enum("QUEUED", "PROCESSING", "COMPLETED", "FAILED", name="document_status").create(bind)

    from sqlalchemy.dialects.postgresql import ENUM

    # Users table
    op.create_table(
        "users",
        sa.Column("id", UUID(as_uuid=False), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("email", sa.String(255), unique=True, nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", ENUM("ADMIN", "USER", name="user_role", create_type=False), nullable=False, server_default="USER"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # Documents table
    op.create_table(
        "documents",
        sa.Column("id", UUID(as_uuid=False), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("user_id", UUID(as_uuid=False), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("filename_original", sa.String(500), nullable=False),
        sa.Column("filename_stored", sa.String(255), nullable=False),
        sa.Column("page_count", sa.Integer, nullable=True),
        sa.Column("status", ENUM("QUEUED", "PROCESSING", "COMPLETED", "FAILED", name="document_status", create_type=False), nullable=False, server_default="QUEUED"),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column("file_size_bytes", sa.BigInteger, nullable=True),
        sa.Column("mime_type", sa.String(100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_documents_user_id", "documents", ["user_id"])
    op.create_index("idx_documents_status", "documents", ["status"])

    # Chunks table
    op.create_table(
        "chunks",
        sa.Column("id", UUID(as_uuid=False), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("document_id", UUID(as_uuid=False), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("text", sa.Text, nullable=False),
        sa.Column("section_heading", sa.String(500), nullable=True),
        sa.Column("page_numbers", ARRAY(sa.Integer), nullable=True),
        sa.Column("clause_reference", sa.String(200), nullable=True),
        sa.Column("token_count", sa.Integer, nullable=False),
        sa.Column("embedding_hash", sa.String(64), nullable=True),
        sa.Column("chunk_index", sa.Integer, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_chunks_document_id", "chunks", ["document_id"])
    op.create_index("idx_chunks_embedding_hash", "chunks", ["embedding_hash"])

    # Query logs table
    op.create_table(
        "query_logs",
        sa.Column("id", UUID(as_uuid=False), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("user_id", UUID(as_uuid=False), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("query_text", sa.Text, nullable=False),
        sa.Column("query_variants", JSONB, nullable=False),
        sa.Column("stages", JSONB, nullable=False),
        sa.Column("timings", JSONB, nullable=False),
        sa.Column("source_chunk_ids", ARRAY(UUID(as_uuid=False)), nullable=False),
        sa.Column("answer_text", sa.Text, nullable=True),
        sa.Column("cached", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_query_logs_user_id", "query_logs", ["user_id"])
    op.create_index("idx_query_logs_created_at", "query_logs", ["created_at"])

    # Cost events table
    op.create_table(
        "cost_events",
        sa.Column("id", UUID(as_uuid=False), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("event_type", sa.String(50), nullable=False),
        sa.Column("reference_id", UUID(as_uuid=False), nullable=True),
        sa.Column("tokens_input", sa.Integer, nullable=True),
        sa.Column("tokens_output", sa.Integer, nullable=True),
        sa.Column("cost_usd", sa.Numeric(10, 6), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_cost_events_type", "cost_events", ["event_type"])
    op.create_index("idx_cost_events_created_at", "cost_events", ["created_at"])

    # User settings table
    op.create_table(
        "user_settings",
        sa.Column("id", UUID(as_uuid=False), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("user_id", UUID(as_uuid=False), sa.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False),
        sa.Column("default_max_sources", sa.Integer, nullable=False, server_default="10"),
        sa.Column("theme", sa.String(10), nullable=False, server_default="light"),
        sa.Column("notify_ingestion_complete", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # System settings table (singleton)
    op.create_table(
        "system_settings",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=False),
        sa.Column("chunking_target_tokens", sa.Integer, nullable=False, server_default="400"),
        sa.Column("chunking_max_tokens", sa.Integer, nullable=False, server_default="600"),
        sa.Column("chunking_overlap_tokens", sa.Integer, nullable=False, server_default="60"),
        sa.Column("retrieval_top_k", sa.Integer, nullable=False, server_default="50"),
        sa.Column("rerank_top_n", sa.Integer, nullable=False, server_default="10"),
        sa.Column("max_sources", sa.Integer, nullable=False, server_default="10"),
        sa.Column("enable_query_rewriting", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("enable_reranker", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("cache_ttl_seconds", sa.Integer, nullable=False, server_default="86400"),
        sa.Column("embedding_batch_size", sa.Integer, nullable=False, server_default="100"),
        sa.Column("cost_limit_usd", sa.Numeric(10, 2), nullable=True),
        sa.Column("max_upload_size_mb", sa.Integer, nullable=False, server_default="100"),
        sa.Column(
            "allowed_mime_types",
            ARRAY(sa.Text),
            nullable=False,
            server_default="{application/pdf,image/tiff,image/png,application/vnd.openxmlformats-officedocument.wordprocessingml.document}",
        ),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("id = 1", name="singleton_check"),
    )


def downgrade() -> None:
    op.drop_table("system_settings")
    op.drop_table("user_settings")
    op.drop_table("cost_events")
    op.drop_table("query_logs")
    op.drop_table("chunks")
    op.drop_table("documents")
    op.drop_table("users")

    sa.Enum(name="document_status").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="user_role").drop(op.get_bind(), checkfirst=True)
