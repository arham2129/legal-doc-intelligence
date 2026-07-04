"""Query endpoints — full RAG pipeline with per-stage timings and cost tracking."""

from __future__ import annotations

import time

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from core.exceptions import NotConfiguredError, QueryNotFoundError
from core.logging import get_logger
from db.session import get_db
from models.document import Chunk, Document
from models.query_log import QueryLog
from models.schemas import (
    CostInfo,
    QueryDebugResponse,
    QueryRequest,
    QueryResponse,
    SourceInfo,
    TimingsInfo,
)
from models.settings import SystemSettings
from models.user import User
from security.rbac import get_current_user, require_admin

logger = get_logger("api.query")

router = APIRouter(prefix="/query", tags=["query"])


@router.post("", response_model=QueryResponse)
async def query(
    body: QueryRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> QueryResponse:
    """Execute a full RAG query pipeline."""
    if settings.GEMINI_API_KEY is None:
        raise NotConfiguredError(
            detail="LLM not configured. Set GEMINI_API_KEY.",
            code="LLM_NOT_CONFIGURED",
        )

    # Check cost limit
    from services.cost_tracker import check_cost_limit, record_cost, calculate_generation_cost
    await check_cost_limit(db)

    # Get system settings
    result = await db.execute(select(SystemSettings).where(SystemSettings.id == 1))
    sys_settings = result.scalar_one_or_none()
    cache_ttl = sys_settings.cache_ttl_seconds if sys_settings else 86400
    enable_rewriting = sys_settings.enable_query_rewriting if sys_settings else True
    enable_reranker = sys_settings.enable_reranker if sys_settings else True
    top_k = sys_settings.retrieval_top_k if sys_settings else 50
    rerank_top_n = sys_settings.rerank_top_n if sys_settings else 10
    max_sources = min(body.max_sources, sys_settings.max_sources if sys_settings else 10)

    total_start = time.time()

    # Check cache
    from services.cache import get_cached_query, set_cached_query
    cached = get_cached_query(body.question, body.document_ids, max_sources)
    if cached:
        cached["cached"] = True
        # Log cached query
        query_log = QueryLog(
            user_id=current_user.id,
            query_text=body.question,
            query_variants=cached.get("query_variants", []),
            stages={},
            timings=cached.get("timings", {}),
            source_chunk_ids=[s["chunk_id"] for s in cached.get("sources", [])],
            answer_text=cached.get("answer", ""),
            cached=True,
        )
        db.add(query_log)
        await db.flush()
        cached["query_id"] = query_log.id
        return QueryResponse(**cached)

    # Step 1-5: Hybrid retrieval
    from services.retriever import hybrid_retrieve
    retrieval = await hybrid_retrieve(
        body.question,
        db,
        user_id=current_user.id,
        top_k=top_k,
        enable_rewriting=enable_rewriting,
        document_ids=body.document_ids,
    )

    timings = dict(retrieval.timings)

    # Get chunk texts for reranking and generation
    chunk_ids = [r.chunk_id for r in retrieval.results]
    chunk_map: dict[str, Chunk] = {}
    if chunk_ids:
        chunk_result = await db.execute(
            select(Chunk).where(Chunk.id.in_(chunk_ids))
        )
        for chunk in chunk_result.scalars().all():
            chunk_map[chunk.id] = chunk

    # Step 6: Rerank
    reranked_results = []
    if enable_reranker and chunk_map:
        t0 = time.time()
        from services.reranker import rerank
        chunk_texts = {cid: c.text for cid, c in chunk_map.items()}
        reranked = rerank(
            body.question,
            chunk_texts,
            chunk_ids,
            top_n=rerank_top_n,
        )
        reranked_results = reranked
        timings["rerank_ms"] = int((time.time() - t0) * 1000)
        # Use reranked order
        final_chunk_ids = [r.chunk_id for r in reranked[:max_sources]]
    else:
        timings["rerank_ms"] = 0
        final_chunk_ids = chunk_ids[:max_sources]

    # Build sources for generation
    sources_for_gen = []
    for idx, cid in enumerate(final_chunk_ids, 1):
        chunk = chunk_map.get(cid)
        if chunk:
            # Get document title
            doc_result = await db.execute(
                select(Document).where(Document.id == chunk.document_id)
            )
            doc = doc_result.scalar_one_or_none()

            sources_for_gen.append({
                "index": idx,
                "chunk_id": cid,
                "document_id": chunk.document_id,
                "document_title": doc.title if doc else "Unknown",
                "section_heading": chunk.section_heading,
                "page_numbers": chunk.page_numbers,
                "text": chunk.text,
                "text_excerpt": chunk.text[:300],
                "relevance_score": next(
                    (r.cross_encoder_score for r in reranked_results if r.chunk_id == cid),
                    next((r.score for r in retrieval.results if r.chunk_id == cid), 0.0),
                ),
            })

    # Step 7: Generate answer
    t0 = time.time()
    from services.generator import generate_answer
    answer_text, input_tokens, output_tokens = generate_answer(
        body.question,
        sources_for_gen,
        max_sources=max_sources,
    )
    timings["generation_ms"] = int((time.time() - t0) * 1000)
    timings["total_ms"] = int((time.time() - total_start) * 1000)

    # Record costs
    gen_cost = calculate_generation_cost(
        input_tokens,
        output_tokens,
        settings.GENERATION_INPUT_COST_PER_1M_TOKENS,
        settings.GENERATION_OUTPUT_COST_PER_1M_TOKENS,
    )

    # Build debug stages
    stages = {
        "faiss_results": retrieval.faiss_results[:20],
        "bm25_results": retrieval.bm25_results[:20],
        "rrf_merged": retrieval.rrf_merged[:20],
        "reranked": [
            {
                "chunk_id": r.chunk_id,
                "cross_encoder_score": r.cross_encoder_score,
                "rank_change": r.rank_change,
            }
            for r in reranked_results[:20]
        ],
        "final_selected": final_chunk_ids,
    }

    # Log query
    query_log = QueryLog(
        user_id=current_user.id,
        query_text=body.question,
        query_variants=retrieval.query_variants,
        stages=stages,
        timings=timings,
        source_chunk_ids=final_chunk_ids,
        answer_text=answer_text,
        cached=False,
    )
    db.add(query_log)
    await db.flush()

    # Record generation cost
    await record_cost(
        db,
        event_type="generation",
        cost_usd=gen_cost,
        reference_id=query_log.id,
        tokens_input=input_tokens,
        tokens_output=output_tokens,
    )

    # Build response
    source_infos = [
        SourceInfo(
            index=s["index"],
            chunk_id=s["chunk_id"],
            document_id=s["document_id"],
            document_title=s["document_title"],
            section_heading=s.get("section_heading"),
            page_numbers=s.get("page_numbers"),
            text_excerpt=s["text_excerpt"],
            relevance_score=s["relevance_score"],
        )
        for s in sources_for_gen
    ]

    response_data = QueryResponse(
        query_id=query_log.id,
        answer=answer_text,
        sources=source_infos,
        query_variants=retrieval.query_variants,
        timings=TimingsInfo(**timings),
        cost=CostInfo(
            embedding_usd=0.0,  # Embedding cost is per-chunk not per-query
            generation_usd=round(gen_cost, 6),
            total_usd=round(gen_cost, 6),
        ),
        cached=False,
    )

    # Cache the result
    set_cached_query(
        body.question,
        body.document_ids,
        max_sources,
        result=response_data.model_dump(),
        ttl_seconds=cache_ttl,
    )

    return response_data


@router.get("/debug/{query_id}", response_model=QueryDebugResponse)
async def get_query_debug(
    query_id: str,
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> QueryDebugResponse:
    """Get full pipeline trace for a query (admin only)."""
    result = await db.execute(
        select(QueryLog).where(QueryLog.id == query_id)
    )
    query_log = result.scalar_one_or_none()

    if query_log is None:
        raise QueryNotFoundError(query_id)

    return QueryDebugResponse(
        query_id=query_log.id,
        original_query=query_log.query_text,
        query_variants=query_log.query_variants,
        stages=query_log.stages,
        timings=query_log.timings,
        cost={},
    )
