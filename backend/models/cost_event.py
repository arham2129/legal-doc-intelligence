"""CostEvent SQLAlchemy model — per-API-call cost tracking."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Index, Integer, Numeric, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from models import Base


class CostEvent(Base):
    __tablename__ = "cost_events"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        server_default=func.gen_random_uuid(),
    )
    event_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # 'ocr', 'embedding', 'generation', 'rewrite'
    reference_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), nullable=True
    )  # document_id or query_log_id
    tokens_input: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tokens_output: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cost_usd: Mapped[float] = mapped_column(Numeric(10, 6), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        Index("idx_cost_events_type", "event_type"),
        Index("idx_cost_events_created_at", "created_at"),
    )
