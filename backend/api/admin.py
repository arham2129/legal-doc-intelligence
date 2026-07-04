"""Admin endpoints — stats, jobs, costs, document management."""

from __future__ import annotations

import os

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.exceptions import DocumentNotFoundError
from core.logging import get_logger
from db.session import get_db
from models.cost_event import CostEvent
from models.document import Chunk, Document, DocumentStatus
from models.query_log import QueryLog
from models.schemas import AdminStatsResponse, CostSummaryResponse
from models.user import User
from security.rbac import require_admin

logger = get_logger("api.admin")

router = APIRouter(prefix="/admin", tags=["admin"])

UPLOAD_DIR = "/app/data/uploads"


@router.get("/stats", response_model=AdminStatsResponse)
async def get_admin_stats(
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> AdminStatsResponse:
    """Get admin dashboard statistics."""
    total_docs = (await db.execute(select(func.count(Document.id)))).scalar() or 0
    total_chunks = (await db.execute(select(func.count(Chunk.id)))).scalar() or 0
    processing = (
        await db.execute(
            select(func.count(Document.id)).where(
                Document.status == DocumentStatus.PROCESSING
            )
        )
    ).scalar() or 0
    failed = (
        await db.execute(
            select(func.count(Document.id)).where(
                Document.status == DocumentStatus.FAILED
            )
        )
    ).scalar() or 0
    total_queries = (await db.execute(select(func.count(QueryLog.id)))).scalar() or 0
    total_users = (await db.execute(select(func.count(User.id)))).scalar() or 0

    return AdminStatsResponse(
        total_documents=total_docs,
        total_chunks=total_chunks,
        documents_processing=processing,
        documents_failed=failed,
        total_queries=total_queries,
        total_users=total_users,
    )


@router.get("/jobs")
async def get_admin_jobs(
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get recent ingestion jobs."""
    result = await db.execute(
        select(Document)
        .where(Document.status.in_([DocumentStatus.PROCESSING, DocumentStatus.COMPLETED, DocumentStatus.FAILED]))
        .order_by(Document.updated_at.desc())
        .limit(50)
    )
    documents = result.scalars().all()

    jobs = []
    for doc in documents:
        chunk_count = (
            await db.execute(
                select(func.count(Chunk.id)).where(Chunk.document_id == doc.id)
            )
        ).scalar() or 0

        jobs.append({
            "document_id": doc.id,
            "title": doc.title,
            "status": doc.status.value,
            "chunks_created": chunk_count,
            "page_count": doc.page_count,
            "error_message": doc.error_message,
            "created_at": doc.created_at.isoformat(),
            "updated_at": doc.updated_at.isoformat(),
        })

    return {"jobs": jobs}


@router.get("/costs", response_model=CostSummaryResponse)
async def get_admin_costs(
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> CostSummaryResponse:
    """Get cost breakdown aggregated by event type."""
    # Aggregate costs by type
    result = await db.execute(
        select(CostEvent.event_type, func.sum(CostEvent.cost_usd))
        .group_by(CostEvent.event_type)
    )
    cost_by_type = {row[0]: float(row[1] or 0) for row in result.fetchall()}

    ocr_cost = cost_by_type.get("ocr", 0.0)
    embedding_cost = cost_by_type.get("embedding", 0.0)
    generation_cost = cost_by_type.get("generation", 0.0) + cost_by_type.get("rewrite", 0.0)
    total_cost = sum(cost_by_type.values())

    # Get document and query counts
    docs_processed = (
        await db.execute(
            select(func.count(Document.id)).where(
                Document.status == DocumentStatus.COMPLETED
            )
        )
    ).scalar() or 0

    queries_served = (await db.execute(select(func.count(QueryLog.id)))).scalar() or 0

    avg_per_doc = total_cost / max(docs_processed, 1)
    avg_per_query = total_cost / max(queries_served, 1) if queries_served > 0 else 0.0

    return CostSummaryResponse(
        period="all_time",
        ocr_cost_usd=round(ocr_cost, 6),
        embedding_cost_usd=round(embedding_cost, 6),
        generation_cost_usd=round(generation_cost, 6),
        total_cost_usd=round(total_cost, 6),
        avg_cost_per_document_usd=round(avg_per_doc, 6),
        avg_cost_per_query_usd=round(avg_per_query, 6),
        documents_processed=docs_processed,
        queries_served=queries_served,
    )


@router.delete("/documents/{document_id}")
async def delete_document(
    document_id: str,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Delete a document and its chunks (admin only)."""
    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()

    if doc is None:
        raise DocumentNotFoundError(document_id)

    # Delete file from disk
    file_path = os.path.join(UPLOAD_DIR, doc.filename_stored)
    if os.path.exists(file_path):
        os.remove(file_path)

    # Delete document (cascades to chunks)
    await db.delete(doc)

    logger.info(
        "document_deleted",
        document_id=document_id,
        admin_id=admin.id,
    )

    return {"detail": f"Document {document_id} deleted", "code": "DOCUMENT_DELETED"}
