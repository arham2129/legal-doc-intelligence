"""Document endpoints — upload, list, detail, chunks, delete."""

from __future__ import annotations

import os
import uuid
from typing import Any

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from core.exceptions import DocumentNotFoundError, InvalidFileError
from core.logging import get_logger
from db.session import get_db
from models.document import Chunk, Document, DocumentStatus
from models.schemas import DocumentListResponse, DocumentResponse, DocumentUploadResponse
from models.user import User
from security.rbac import get_current_user

logger = get_logger("api.documents")

router = APIRouter(prefix="/documents", tags=["documents"])

UPLOAD_DIR = "/app/data/uploads"

# Allowed MIME types — validated against system_settings at upload time
DEFAULT_ALLOWED_MIMES = {
    "application/pdf",
    "image/tiff",
    "image/png",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentUploadResponse:
    """Upload a legal document for processing."""
    # Validate MIME type
    if file.content_type not in DEFAULT_ALLOWED_MIMES:
        raise InvalidFileError(
            detail=f"File type '{file.content_type}' not allowed. "
            f"Accepted: {', '.join(sorted(DEFAULT_ALLOWED_MIMES))}"
        )

    # Validate file size
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    content = await file.read()
    if len(content) > max_bytes:
        raise InvalidFileError(
            detail=f"File exceeds maximum size of {settings.MAX_UPLOAD_SIZE_MB}MB"
        )

    # Generate UUID filename and save
    file_ext = os.path.splitext(file.filename or "document")[1] or ".pdf"
    stored_filename = f"{uuid.uuid4()}{file_ext}"
    file_path = os.path.join(UPLOAD_DIR, stored_filename)

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    with open(file_path, "wb") as f:
        f.write(content)

    # Create document record
    doc = Document(
        user_id=current_user.id,
        title=file.filename or "Untitled Document",
        filename_original=file.filename or "unknown",
        filename_stored=stored_filename,
        file_size_bytes=len(content),
        mime_type=file.content_type,
        status=DocumentStatus.QUEUED,
    )
    db.add(doc)
    await db.flush()

    logger.info(
        "document_uploaded",
        document_id=doc.id,
        user_id=current_user.id,
        filename=file.filename,
        size_bytes=len(content),
    )

    return DocumentUploadResponse(
        document_id=doc.id,
        filename=file.filename or "unknown",
        status=doc.status.value,
        job_id=None,  # Will be set when ingestion starts
    )


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentListResponse:
    """List documents for the current user."""
    # Get documents
    result = await db.execute(
        select(Document)
        .where(Document.user_id == current_user.id)
        .order_by(Document.created_at.desc())
    )
    documents = result.scalars().all()

    # Get chunk counts per document
    doc_responses = []
    for doc in documents:
        count_result = await db.execute(
            select(func.count(Chunk.id)).where(Chunk.document_id == doc.id)
        )
        chunk_count = count_result.scalar() or 0

        doc_responses.append(
            DocumentResponse(
                id=doc.id,
                title=doc.title,
                filename_original=doc.filename_original,
                page_count=doc.page_count,
                status=doc.status.value,
                error_message=doc.error_message,
                file_size_bytes=doc.file_size_bytes,
                mime_type=doc.mime_type,
                created_at=doc.created_at,
                updated_at=doc.updated_at,
                chunk_count=chunk_count,
            )
        )

    return DocumentListResponse(documents=doc_responses, total=len(doc_responses))


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    """Get document detail with chunk count."""
    result = await db.execute(
        select(Document).where(
            Document.id == document_id,
            Document.user_id == current_user.id,
        )
    )
    doc = result.scalar_one_or_none()

    if doc is None:
        raise DocumentNotFoundError(document_id)

    count_result = await db.execute(
        select(func.count(Chunk.id)).where(Chunk.document_id == doc.id)
    )
    chunk_count = count_result.scalar() or 0

    return DocumentResponse(
        id=doc.id,
        title=doc.title,
        filename_original=doc.filename_original,
        page_count=doc.page_count,
        status=doc.status.value,
        error_message=doc.error_message,
        file_size_bytes=doc.file_size_bytes,
        mime_type=doc.mime_type,
        created_at=doc.created_at,
        updated_at=doc.updated_at,
        chunk_count=chunk_count,
    )


@router.get("/{document_id}/chunks")
async def list_document_chunks(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[dict[str, Any]]:
    """Return all chunks for a document, ordered by chunk_index."""
    # Verify ownership
    result = await db.execute(
        select(Document).where(
            Document.id == document_id,
            Document.user_id == current_user.id,
        )
    )
    if result.scalar_one_or_none() is None:
        raise DocumentNotFoundError(document_id)

    chunk_result = await db.execute(
        select(Chunk)
        .where(Chunk.document_id == document_id)
        .order_by(Chunk.chunk_index)
    )
    chunks = chunk_result.scalars().all()

    return [
        {
            "id": c.id,
            "text": c.text,
            "section_heading": c.section_heading,
            "page_numbers": c.page_numbers,
            "clause_reference": c.clause_reference,
            "token_count": c.token_count,
            "chunk_index": c.chunk_index,
        }
        for c in chunks
    ]


@router.delete("/{document_id}", status_code=204)
async def delete_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Delete a document and its chunks. FAISS entries become orphans
    (they will simply not match any chunk on retrieval)."""
    result = await db.execute(
        select(Document).where(
            Document.id == document_id,
            Document.user_id == current_user.id,
        )
    )
    doc = result.scalar_one_or_none()
    if doc is None:
        raise DocumentNotFoundError(document_id)

    # Remove stored file
    stored_path = os.path.join(UPLOAD_DIR, doc.filename_stored)
    if os.path.exists(stored_path):
        try:
            os.remove(stored_path)
        except OSError as exc:
            logger.warning("delete_file_failed", path=stored_path, error=str(exc))

    # Cascade delete chunks then document (FK cascade handles it, but be explicit)
    await db.execute(delete(Chunk).where(Chunk.document_id == document_id))
    await db.delete(doc)

    logger.info(
        "document_deleted",
        document_id=document_id,
        user_id=current_user.id,
    )
