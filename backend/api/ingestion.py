"""Ingestion endpoints — start ingestion, check status."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from core.exceptions import NotConfiguredError, DocumentNotFoundError
from core.logging import get_logger
from db.session import get_db
from models.document import Document, DocumentStatus
from models.schemas import IngestionStartRequest, IngestionStatusResponse
from models.user import User
from security.rbac import get_current_user

logger = get_logger("api.ingestion")

router = APIRouter(prefix="/ingestion", tags=["ingestion"])


@router.post("/start", response_model=IngestionStatusResponse)
async def start_ingestion(
    body: IngestionStartRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> IngestionStatusResponse:
    """Start ingestion pipeline for specified documents."""
    if settings.GEMINI_API_KEY is None:
        raise NotConfiguredError(
            detail="Embedding API not configured. Set GEMINI_API_KEY.",
            code="EMBEDDING_NOT_CONFIGURED",
        )

    # Get documents to process
    if body.document_ids:
        result = await db.execute(
            select(Document).where(
                Document.id.in_(body.document_ids),
                Document.user_id == current_user.id,
                Document.status == DocumentStatus.QUEUED,
            )
        )
    else:
        # Process all QUEUED documents for this user
        result = await db.execute(
            select(Document).where(
                Document.user_id == current_user.id,
                Document.status == DocumentStatus.QUEUED,
            )
        )

    documents = list(result.scalars().all())

    if not documents:
        return IngestionStatusResponse(
            job_id="none",
            status="COMPLETED",
            documents_total=0,
            documents_processed=0,
        )

    # Dispatch Celery tasks
    from services.ingestion import ingest_document
    import uuid
    import redis
    import json

    job_id = uuid.uuid4().hex if documents else "none"

    task_ids = []
    doc_ids = []
    for doc in documents:
        task = ingest_document.delay(doc.id)
        task_ids.append(task.id)
        doc_ids.append(doc.id)

    if job_id != "none":
        redis_client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)
        redis_client.setex(f"job:{job_id}:docs", 86400 * 7, json.dumps(doc_ids))

    logger.info(
        "ingestion_started",
        job_id=job_id,
        document_count=len(documents),
        user_id=current_user.id,
    )

    return IngestionStatusResponse(
        job_id=job_id,
        status="PROCESSING",
        documents_total=len(documents),
    )


@router.get("/status/{job_id}", response_model=IngestionStatusResponse)
async def get_ingestion_status(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> IngestionStatusResponse:
    """Get ingestion job status by checking document statuses."""
    import redis
    import json

    redis_client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)
    doc_ids_str = redis_client.get(f"job:{job_id}:docs")

    if not doc_ids_str:
        return IngestionStatusResponse(
            job_id=job_id,
            status="COMPLETED",
            documents_total=0,
            documents_processed=0,
            documents_failed=0,
            chunks_created=0,
            errors=[],
        )

    doc_ids = json.loads(doc_ids_str)

    # Get user's documents and their statuses
    result = await db.execute(
        select(Document).where(
            Document.id.in_(doc_ids),
            Document.user_id == current_user.id
        ).order_by(Document.updated_at.desc())
    )
    docs = list(result.scalars().all())

    total = len(docs)
    processed = sum(1 for d in docs if d.status == DocumentStatus.COMPLETED)
    failed = sum(1 for d in docs if d.status == DocumentStatus.FAILED)
    processing = sum(1 for d in docs if d.status == DocumentStatus.PROCESSING)

    errors = [d.error_message for d in docs if d.status == DocumentStatus.FAILED and d.error_message]

    if processing > 0:
        status = "PROCESSING"
    elif failed > 0 and processed == 0:
        status = "FAILED"
    else:
        status = "COMPLETED"

    # Count total chunks
    from sqlalchemy import func
    from models.document import Chunk
    chunks_result = await db.execute(
        select(func.count(Chunk.id)).where(
            Chunk.document_id.in_([d.id for d in docs if d.status == DocumentStatus.COMPLETED])
        )
    )
    chunks_created = chunks_result.scalar() or 0

    return IngestionStatusResponse(
        job_id=job_id,
        status=status,
        documents_total=total,
        documents_processed=processed,
        documents_failed=failed,
        chunks_created=chunks_created,
        errors=errors,
    )
