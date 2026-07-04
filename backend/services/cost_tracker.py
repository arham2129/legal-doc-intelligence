"""Track API costs per document and per query.

Records cost_event rows for every billable API call. Enforces cost limits
from system_settings.
"""

from __future__ import annotations

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from core.exceptions import CostLimitExceededError
from core.logging import get_logger
from models.cost_event import CostEvent
from models.settings import SystemSettings

logger = get_logger("services.cost_tracker")


async def check_cost_limit(db: AsyncSession) -> None:
    """Check if cumulative costs exceed the configured limit.

    Raises CostLimitExceededError if limit is exceeded.
    """
    result = await db.execute(
        select(SystemSettings.cost_limit_usd).where(SystemSettings.id == 1)
    )
    limit = result.scalar_one_or_none()

    if limit is None:
        return  # No limit set

    total = await db.execute(select(func.sum(CostEvent.cost_usd)))
    current_total = float(total.scalar() or 0)

    if current_total >= float(limit):
        raise CostLimitExceededError()


async def record_cost(
    db: AsyncSession,
    event_type: str,
    cost_usd: float,
    reference_id: str | None = None,
    tokens_input: int | None = None,
    tokens_output: int | None = None,
) -> CostEvent:
    """Record a cost event in the database.

    Args:
        db: Database session.
        event_type: One of 'ocr', 'embedding', 'generation', 'rewrite'.
        cost_usd: Cost in USD.
        reference_id: Document ID or query log ID.
        tokens_input: Input token count.
        tokens_output: Output token count.

    Returns:
        The created CostEvent.
    """
    event = CostEvent(
        event_type=event_type,
        reference_id=reference_id,
        tokens_input=tokens_input,
        tokens_output=tokens_output,
        cost_usd=cost_usd,
    )
    db.add(event)
    await db.flush()

    logger.info(
        "cost_recorded",
        event_type=event_type,
        cost_usd=cost_usd,
        reference_id=reference_id,
        tokens_input=tokens_input,
        tokens_output=tokens_output,
    )

    return event


def calculate_ocr_cost(page_count: int, cost_per_1k: float = 1.50) -> float:
    """Calculate OCR cost based on page count."""
    return (page_count / 1000) * cost_per_1k


def calculate_embedding_cost(token_count: int, cost_per_1k: float = 0.00025) -> float:
    """Calculate embedding cost based on token count."""
    return (token_count / 1000) * cost_per_1k


def calculate_generation_cost(
    input_tokens: int,
    output_tokens: int,
    input_cost_per_1m: float = 0.0375,
    output_cost_per_1m: float = 0.15,
) -> float:
    """Calculate Gemini generation cost."""
    input_cost = (input_tokens / 1_000_000) * input_cost_per_1m
    output_cost = (output_tokens / 1_000_000) * output_cost_per_1m
    return input_cost + output_cost
