"""UserSettings and SystemSettings SQLAlchemy models."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models import Base


class UserSettings(Base):
    __tablename__ = "user_settings"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        server_default=func.gen_random_uuid(),
    )
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    default_max_sources: Mapped[int] = mapped_column(
        Integer, nullable=False, default=10, server_default="10"
    )
    theme: Mapped[str] = mapped_column(
        String(10), nullable=False, default="light", server_default="light"
    )
    notify_ingestion_complete: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    user = relationship("User", back_populates="user_settings")


class SystemSettings(Base):
    """Singleton table — exactly one row, enforced by CHECK constraint."""

    __tablename__ = "system_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    chunking_target_tokens: Mapped[int] = mapped_column(
        Integer, nullable=False, default=400, server_default="400"
    )
    chunking_max_tokens: Mapped[int] = mapped_column(
        Integer, nullable=False, default=600, server_default="600"
    )
    chunking_overlap_tokens: Mapped[int] = mapped_column(
        Integer, nullable=False, default=60, server_default="60"
    )
    retrieval_top_k: Mapped[int] = mapped_column(
        Integer, nullable=False, default=50, server_default="50"
    )
    rerank_top_n: Mapped[int] = mapped_column(
        Integer, nullable=False, default=10, server_default="10"
    )
    max_sources: Mapped[int] = mapped_column(
        Integer, nullable=False, default=10, server_default="10"
    )
    enable_query_rewriting: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    enable_reranker: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    cache_ttl_seconds: Mapped[int] = mapped_column(
        Integer, nullable=False, default=86400, server_default="86400"
    )
    embedding_batch_size: Mapped[int] = mapped_column(
        Integer, nullable=False, default=100, server_default="100"
    )
    cost_limit_usd: Mapped[float | None] = mapped_column(
        Numeric(10, 2), nullable=True, default=None
    )
    max_upload_size_mb: Mapped[int] = mapped_column(
        Integer, nullable=False, default=100, server_default="100"
    )
    allowed_mime_types: Mapped[list[str]] = mapped_column(
        ARRAY(Text),
        nullable=False,
        server_default="{application/pdf,image/tiff,image/png,application/vnd.openxmlformats-officedocument.wordprocessingml.document}",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    __table_args__ = (CheckConstraint("id = 1", name="singleton_check"),)
