"""Hybrid retrieval: FAISS + BM25 → RRF merge → deduplicate.

Includes query rewriting using Gemini for expanded coverage.
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass, field

import faiss
import numpy as np
from rank_bm25 import BM25Okapi
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from core.exceptions import NotConfiguredError
from core.logging import get_logger
from models.document import Chunk

logger = get_logger("services.retriever")


@dataclass
class RetrievalResult:
    """A single retrieval result."""

    chunk_id: str
    score: float
    source: str = ""  # "faiss", "bm25", "rrf"
    variant_index: int = 0


@dataclass
class RetrievalOutput:
    """Complete retrieval pipeline output with debug info."""

    results: list[RetrievalResult] = field(default_factory=list)
    faiss_results: list[dict] = field(default_factory=list)
    bm25_results: list[dict] = field(default_factory=list)
    rrf_merged: list[dict] = field(default_factory=list)
    query_variants: list[str] = field(default_factory=list)
    timings: dict = field(default_factory=dict)


def _load_faiss_indices() -> list[tuple[faiss.Index, str]]:
    """Load all FAISS index shards from disk (memory-mapped)."""
    index_dir = settings.FAISS_INDEX_DIR
    indices = []

    if not os.path.isdir(index_dir):
        return indices

    for filename in sorted(os.listdir(index_dir)):
        if filename.endswith(".index"):
            path = os.path.join(index_dir, filename)
            try:
                idx = faiss.read_index(path, faiss.IO_FLAG_MMAP)
                indices.append((idx, filename))
                logger.info("faiss_index_loaded", filename=filename, vectors=idx.ntotal)
            except Exception as e:
                logger.error("faiss_index_load_error", filename=filename, error=str(e))

    return indices


def _faiss_search(
    query_embedding: list[float],
    top_k: int = 30,
) -> list[RetrievalResult]:
    """Search all FAISS shards for nearest neighbors.

    Resolves FAISS integer IDs back to chunk UUIDs using sidecar mappings.
    """
    indices = _load_faiss_indices()
    if not indices:
        return []

    query_vec = np.array([query_embedding], dtype=np.float32)
    faiss.normalize_L2(query_vec)

    raw_results: list[tuple[int, float]] = []
    for idx, filename in indices:
        k = min(top_k, idx.ntotal)
        if k <= 0:
            continue
        scores, ids = idx.search(query_vec, k)

        for score, id_val in zip(scores[0], ids[0]):
            if id_val >= 0:
                raw_results.append((int(id_val), float(score)))

    if not raw_results:
        return []

    # Resolve FAISS int IDs → chunk UUIDs via sidecar mapping
    from services.ingestion import resolve_faiss_ids

    int_ids = [r[0] for r in raw_results]
    id_map = resolve_faiss_ids(int_ids)

    all_results = []
    for int_id, score in raw_results:
        chunk_uuid = id_map.get(int_id)
        if chunk_uuid:
            all_results.append(RetrievalResult(
                chunk_id=chunk_uuid,
                score=score,
                source="faiss",
            ))

    # Sort by score descending, take top_k
    all_results.sort(key=lambda x: x.score, reverse=True)
    return all_results[:top_k]


def _build_bm25_index(chunks: list[Chunk]) -> tuple[BM25Okapi, list[str]]:
    """Build BM25 index from chunk texts."""
    tokenized = [chunk.text.lower().split() for chunk in chunks]
    chunk_ids = [chunk.id for chunk in chunks]
    bm25 = BM25Okapi(tokenized)
    return bm25, chunk_ids


def _bm25_search(
    query: str,
    chunks: list[Chunk],
    top_k: int = 30,
) -> list[RetrievalResult]:
    """Search chunks using BM25."""
    if not chunks:
        return []

    bm25, chunk_ids = _build_bm25_index(chunks)
    tokenized_query = query.lower().split()
    scores = bm25.get_scores(tokenized_query)

    # Get top-k indices
    top_indices = np.argsort(scores)[::-1][:top_k]

    results = []
    for idx in top_indices:
        if scores[idx] > 0:
            results.append(RetrievalResult(
                chunk_id=chunk_ids[idx],
                score=float(scores[idx]),
                source="bm25",
            ))

    return results


def _rrf_merge(
    result_lists: list[list[RetrievalResult]],
    k: int = 60,
) -> list[RetrievalResult]:
    """Merge multiple ranked lists using Reciprocal Rank Fusion."""
    rrf_scores: dict[str, float] = {}

    for results in result_lists:
        for rank, result in enumerate(results):
            if result.chunk_id not in rrf_scores:
                rrf_scores[result.chunk_id] = 0.0
            rrf_scores[result.chunk_id] += 1.0 / (k + rank + 1)

    # Sort by RRF score
    sorted_items = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)

    return [
        RetrievalResult(chunk_id=chunk_id, score=score, source="rrf")
        for chunk_id, score in sorted_items
    ]


def _deduplicate(results: list[RetrievalResult]) -> list[RetrievalResult]:
    """Deduplicate results by chunk_id, keeping highest score."""
    seen = {}
    for result in results:
        if result.chunk_id not in seen or result.score > seen[result.chunk_id].score:
            seen[result.chunk_id] = result
    return list(seen.values())


def rewrite_query(query: str) -> list[str]:
    """Expand query into 3 variants using Gemini.

    Returns:
        List of 3 query variants: original intent, keyword-dense, semantic paraphrase.
    """
    if settings.GEMINI_API_KEY is None:
        return [query]

    try:
        from google import genai

        client = genai.Client(api_key=settings.GEMINI_API_KEY)

        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=f"""Rewrite the following legal query into exactly 3 variants for search retrieval.
Return ONLY the 3 variants, one per line, no numbering or labels.

Variant 1: Original intent (preserve meaning, clear phrasing)
Variant 2: Keyword-dense legal phrasing (use precise legal terminology)
Variant 3: Semantic paraphrase (different wording, same meaning)

Query: {query}""",
        )

        variants = [line.strip() for line in response.text.strip().split("\n") if line.strip()]
        # Ensure we always have at least the original
        if not variants:
            return [query]
        return variants[:3]
    except Exception as e:
        logger.warning("query_rewrite_failed", error=str(e))
        return [query]


async def hybrid_retrieve(
    query: str,
    db: AsyncSession,
    *,
    user_id: str,
    top_k: int = 50,
    enable_rewriting: bool = True,
    document_ids: list[str] | None = None,
) -> RetrievalOutput:
    """Execute full hybrid retrieval pipeline.

    1. Query rewriting (3 variants)
    2. FAISS search per variant
    3. BM25 search per variant
    4. RRF merge
    5. Deduplication
    """
    output = RetrievalOutput()
    timings = {}

    # Step 1: Query rewriting
    t0 = time.time()
    if enable_rewriting:
        variants = rewrite_query(query)
    else:
        variants = [query]
    timings["query_rewrite_ms"] = int((time.time() - t0) * 1000)
    output.query_variants = variants

    # Load chunks for BM25
    from models.document import Document
    chunk_query = select(Chunk).join(Document, Chunk.document_id == Document.id).where(Document.user_id == user_id)
    if document_ids:
        chunk_query = chunk_query.where(Chunk.document_id.in_(document_ids))

    result = await db.execute(chunk_query)
    all_chunks = list(result.scalars().all())

    if not all_chunks:
        output.timings = timings
        return output

    # Step 2: FAISS search per variant
    t0 = time.time()
    faiss_results_all: list[RetrievalResult] = []
    try:
        from services.embedder import embed_query

        for vi, variant in enumerate(variants):
            embedding = embed_query(variant)
            results = _faiss_search(embedding, top_k=30)
            for r in results:
                r.variant_index = vi
            faiss_results_all.extend(results)
            output.faiss_results.extend([
                {"chunk_id": r.chunk_id, "score": r.score, "variant_index": vi}
                for r in results
            ])
    except Exception as e:
        logger.warning("faiss_search_failed", error=str(e))
    timings["faiss_search_ms"] = int((time.time() - t0) * 1000)

    # Step 3: BM25 search per variant
    t0 = time.time()
    bm25_results_all: list[RetrievalResult] = []
    for vi, variant in enumerate(variants):
        results = _bm25_search(variant, all_chunks, top_k=30)
        for r in results:
            r.variant_index = vi
        bm25_results_all.extend(results)
        output.bm25_results.extend([
            {"chunk_id": r.chunk_id, "score": r.score, "variant_index": vi}
            for r in results
        ])
    timings["bm25_search_ms"] = int((time.time() - t0) * 1000)

    # Step 4: RRF merge
    t0 = time.time()
    merged = _rrf_merge([faiss_results_all, bm25_results_all], k=60)
    output.rrf_merged = [
        {"chunk_id": r.chunk_id, "rrf_score": r.score}
        for r in merged
    ]
    timings["rrf_merge_ms"] = int((time.time() - t0) * 1000)

    # Step 5: Deduplicate and limit
    deduped = _deduplicate(merged)
    output.results = deduped[:top_k]
    output.timings = timings

    logger.info(
        "hybrid_retrieval_complete",
        variants=len(variants),
        faiss_results=len(faiss_results_all),
        bm25_results=len(bm25_results_all),
        merged=len(merged),
        final=len(output.results),
    )

    return output
