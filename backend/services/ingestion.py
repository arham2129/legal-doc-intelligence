"""Celery app and ingestion tasks.

Pipeline: parse (OCR) → chunk → embed → index (FAISS).
"""

from __future__ import annotations

import os
import uuid

import faiss
import numpy as np
from celery import Celery
from sqlalchemy import create_engine, select, update
from sqlalchemy.orm import Session, sessionmaker

from config import settings
from core.logging import get_logger

logger = get_logger("services.ingestion")

# ── Celery App ──────────────────────────────────────────────────────────

celery_app = Celery(
    "legal_rag",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)

# Sync engine for Celery workers (Celery is sync, not async)
_sync_url = settings.DATABASE_URL.replace(
    "postgresql+asyncpg://", "postgresql+psycopg2://"
).replace("postgresql://", "postgresql+psycopg2://")

_sync_engine = create_engine(_sync_url, pool_size=5, max_overflow=10)
_SyncSession = sessionmaker(_sync_engine, expire_on_commit=False)


def _get_sync_session() -> Session:
    """Get a synchronous database session for Celery tasks."""
    return _SyncSession()


# ── FAISS Index Management ──────────────────────────────────────────────

import hashlib
import json


def _get_shard_path(shard_index: int) -> str:
    """Get filesystem path for a FAISS shard."""
    os.makedirs(settings.FAISS_INDEX_DIR, exist_ok=True)
    return os.path.join(settings.FAISS_INDEX_DIR, f"shard_{shard_index:04d}.index")


def _get_mapping_path(shard_path: str) -> str:
    """Get the sidecar mapping path for a FAISS shard.

    Each .index file has a corresponding .map.json that stores
    the int_id → chunk_uuid mapping required to resolve search results.
    """
    return shard_path.replace(".index", ".map.json")


def _load_shard_mapping(shard_path: str) -> dict[int, str]:
    """Load the int_id → chunk_uuid mapping for a shard."""
    map_path = _get_mapping_path(shard_path)
    if os.path.exists(map_path):
        with open(map_path, "r") as f:
            # JSON keys are strings; convert back to int
            return {int(k): v for k, v in json.load(f).items()}
    return {}


def _save_shard_mapping(shard_path: str, mapping: dict[int, str]) -> None:
    """Persist the int_id → chunk_uuid mapping for a shard."""
    map_path = _get_mapping_path(shard_path)
    with open(map_path, "w") as f:
        # JSON keys must be strings
        json.dump({str(k): v for k, v in mapping.items()}, f)


def _chunk_uuid_to_int(chunk_id: str) -> int:
    """Deterministically convert a chunk UUID to a FAISS-compatible int64."""
    return int(hashlib.sha256(chunk_id.encode()).hexdigest()[:15], 16)


def resolve_faiss_ids(int_ids: list[int]) -> dict[int, str]:
    """Resolve FAISS integer IDs back to chunk UUIDs.

    Scans all shard mappings. Called by the retriever after FAISS search.
    """
    index_dir = settings.FAISS_INDEX_DIR
    if not os.path.isdir(index_dir):
        return {}

    # Build a combined mapping from all shards
    combined: dict[int, str] = {}
    for filename in sorted(os.listdir(index_dir)):
        if filename.endswith(".map.json"):
            path = os.path.join(index_dir, filename)
            with open(path, "r") as f:
                for k, v in json.load(f).items():
                    combined[int(k)] = v

    return {iid: combined[iid] for iid in int_ids if iid in combined}


def _save_embeddings_to_faiss(
    chunk_ids: list[str],
    embeddings: list[list[float]],
) -> None:
    """Save embeddings to FAISS index with ID mapping.

    Uses IndexFlatIP wrapped in IndexIDMap2 for ID tracking.
    Appends to the latest shard or creates a new one.
    Writes a .map.json sidecar mapping int_id → chunk_uuid.
    """
    if not embeddings:
        return

    from filelock import FileLock
    os.makedirs(settings.FAISS_INDEX_DIR, exist_ok=True)
    lock_path = os.path.join(settings.FAISS_INDEX_DIR, "faiss_write.lock")

    with FileLock(lock_path, timeout=120):
        dim = len(embeddings[0])
        vectors = np.array(embeddings, dtype=np.float32)
        faiss.normalize_L2(vectors)

        # Convert UUIDs to int64 IDs for FAISS
        int_ids = np.array(
            [_chunk_uuid_to_int(cid) for cid in chunk_ids],
            dtype=np.int64,
        )

        # Build the new mapping entries
        new_mapping = {int(iid): cid for iid, cid in zip(int_ids, chunk_ids)}

        # Find latest shard or create new one
        shard_files = sorted(
            f for f in os.listdir(settings.FAISS_INDEX_DIR)
            if f.endswith(".index")
        ) if os.path.isdir(settings.FAISS_INDEX_DIR) else []

        if shard_files:
            latest_path = os.path.join(settings.FAISS_INDEX_DIR, shard_files[-1])
            existing_index = faiss.read_index(latest_path)

            if existing_index.ntotal + len(embeddings) <= settings.FAISS_SHARD_SIZE:
                # Append to existing shard
                existing_index.add_with_ids(vectors, int_ids)
                faiss.write_index(existing_index, latest_path)

                # Merge into existing mapping
                existing_mapping = _load_shard_mapping(latest_path)
                existing_mapping.update(new_mapping)
                _save_shard_mapping(latest_path, existing_mapping)

                logger.info(
                    "faiss_appended_to_shard",
                    shard=shard_files[-1],
                    new_vectors=len(embeddings),
                    total=existing_index.ntotal,
                )
                return

        # Create new shard
        shard_idx = len(shard_files)
        index = faiss.IndexIDMap2(faiss.IndexFlatIP(dim))
        index.add_with_ids(vectors, int_ids)

        path = _get_shard_path(shard_idx)
        faiss.write_index(index, path)
        _save_shard_mapping(path, new_mapping)

        logger.info(
            "faiss_new_shard_created",
            shard=f"shard_{shard_idx:04d}.index",
            vectors=len(embeddings),
        )




# ── Celery Tasks ────────────────────────────────────────────────────────

@celery_app.task(bind=True, name="ingest_document", max_retries=3)
def ingest_document(self, document_id: str) -> dict:
    """Full ingestion pipeline for a single document.

    Steps:
    1. Extract text (OCR)
    2. Chunk text
    3. Embed chunks
    4. Save to FAISS index
    5. Update database
    """
    session = _get_sync_session()

    try:
        from models.document import Document, DocumentStatus, Chunk
        from services.ocr import extract_text
        from services.chunker import chunk_document
        from services.embedder import embed_texts, compute_embedding_hash
        from services.cost_tracker import (
            calculate_ocr_cost,
            calculate_embedding_cost,
        )
        from models.cost_event import CostEvent

        # Update status to PROCESSING
        session.execute(
            update(Document)
            .where(Document.id == document_id)
            .values(status="PROCESSING")
        )
        session.commit()

        # Get document
        doc = session.execute(
            select(Document).where(Document.id == document_id)
        ).scalar_one_or_none()

        if doc is None:
            logger.error("document_not_found_for_ingestion", document_id=document_id)
            return {"status": "failed", "error": "Document not found"}

        file_path = os.path.join("/app/data/uploads", doc.filename_stored)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Upload file not found: {file_path}")

        # Step 1: OCR
        logger.info("ingestion_step_ocr", document_id=document_id)
        text, page_count = extract_text(file_path)

        # Update page count
        session.execute(
            update(Document)
            .where(Document.id == document_id)
            .values(page_count=page_count)
        )
        session.commit()

        # Record OCR cost
        ocr_cost = calculate_ocr_cost(page_count, settings.OCR_COST_PER_1K_PAGES)
        session.add(CostEvent(
            event_type="ocr",
            reference_id=document_id,
            cost_usd=ocr_cost,
        ))
        session.commit()

        if not text.strip():
            raise ValueError("No text extracted from document")

        # Step 2: Get system settings for chunking params
        from models.settings import SystemSettings
        sys_settings = session.execute(
            select(SystemSettings).where(SystemSettings.id == 1)
        ).scalar_one_or_none()

        target_tokens = sys_settings.chunking_target_tokens if sys_settings else 400
        max_tokens = sys_settings.chunking_max_tokens if sys_settings else 600
        overlap_tokens = sys_settings.chunking_overlap_tokens if sys_settings else 60
        batch_size = sys_settings.embedding_batch_size if sys_settings else 100

        # Step 2: Chunk
        logger.info("ingestion_step_chunk", document_id=document_id)
        chunks = chunk_document(
            text,
            page_count,
            target_tokens=target_tokens,
            max_tokens=max_tokens,
            overlap_tokens=overlap_tokens,
        )

        if not chunks:
            raise ValueError("No chunks produced from document text")

        # Step 3: Save chunks to DB
        chunk_records = []
        for chunk in chunks:
            chunk_record = Chunk(
                document_id=document_id,
                text=chunk.text,
                section_heading=chunk.section_heading,
                page_numbers=chunk.page_numbers,
                clause_reference=chunk.clause_reference,
                token_count=chunk.token_count,
                embedding_hash=compute_embedding_hash(chunk.text),
                chunk_index=chunk.chunk_index,
            )
            session.add(chunk_record)
            chunk_records.append(chunk_record)

        session.commit()

        # Step 4: Embed
        logger.info("ingestion_step_embed", document_id=document_id, chunk_count=len(chunk_records))
        chunk_texts = [c.text for c in chunk_records]
        total_tokens = sum(c.token_count for c in chunks)

        embeddings = embed_texts(chunk_texts, batch_size=batch_size)

        # Record embedding cost
        emb_cost = calculate_embedding_cost(total_tokens, settings.EMBEDDING_COST_PER_1K_TOKENS)
        session.add(CostEvent(
            event_type="embedding",
            reference_id=document_id,
            tokens_input=total_tokens,
            cost_usd=emb_cost,
        ))
        session.commit()

        # Step 5: Save to FAISS
        logger.info("ingestion_step_faiss", document_id=document_id)
        chunk_ids_for_faiss = [c.id for c in chunk_records]
        _save_embeddings_to_faiss(chunk_ids_for_faiss, embeddings)

        # Mark as completed
        session.execute(
            update(Document)
            .where(Document.id == document_id)
            .values(status="COMPLETED")
        )
        session.commit()

        logger.info(
            "ingestion_complete",
            document_id=document_id,
            chunks=len(chunk_records),
            pages=page_count,
        )

        return {
            "status": "completed",
            "document_id": document_id,
            "chunks_created": len(chunk_records),
            "page_count": page_count,
        }

    except Exception as e:
        logger.error(
            "ingestion_failed",
            document_id=document_id,
            error=str(e),
        )
        # Discard partial work and recover from a failed flush before updating status.
        try:
            session.rollback()
            session.execute(
                update(Document)
                .where(Document.id == document_id)
                .values(status="FAILED", error_message=str(e)[:500])
            )
            session.commit()
        except Exception:
            session.rollback()

        return {"status": "failed", "document_id": document_id, "error": str(e)}
    finally:
        session.close()
