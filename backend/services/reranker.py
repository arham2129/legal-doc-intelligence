"""Cross-encoder reranking using sentence-transformers.

Reranks retrieval results using a cross-encoder model for more accurate relevance scoring.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

from core.logging import get_logger

logger = get_logger("services.reranker")

# Lazy-loaded model singleton
_model = None


def _get_model():
    """Lazy-load the cross-encoder model."""
    global _model
    if _model is None:
        from sentence_transformers import CrossEncoder

        _model = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-12-v2")
        logger.info("reranker_model_loaded", model="cross-encoder/ms-marco-MiniLM-L-12-v2")
    return _model


@dataclass
class RerankResult:
    """A reranked result with score delta."""

    chunk_id: str
    original_rank: int
    new_rank: int
    cross_encoder_score: float
    rank_change: str  # e.g., "+3", "-2", "0"


def rerank(
    query: str,
    chunk_texts: dict[str, str],  # chunk_id -> text
    chunk_ids_ranked: list[str],  # ordered by initial ranking
    top_n: int = 10,
) -> list[RerankResult]:
    """Rerank chunks using cross-encoder.

    Args:
        query: Original query string.
        chunk_texts: Mapping of chunk_id to chunk text.
        chunk_ids_ranked: Chunk IDs in their initial ranking order.
        top_n: Number of top results to return.

    Returns:
        List of RerankResult with new rankings and score deltas.
    """
    if not chunk_ids_ranked:
        return []

    t0 = time.time()

    model = _get_model()

    # Prepare query-document pairs
    pairs = []
    valid_ids = []
    for chunk_id in chunk_ids_ranked:
        text = chunk_texts.get(chunk_id, "")
        if text:
            pairs.append([query, text])
            valid_ids.append(chunk_id)

    if not pairs:
        return []

    # Score all pairs
    scores = model.predict(pairs)

    # Create ranked results
    scored = list(zip(valid_ids, scores))
    scored.sort(key=lambda x: x[1], reverse=True)

    # Build rank mapping
    original_rank_map = {cid: rank for rank, cid in enumerate(chunk_ids_ranked)}

    results = []
    for new_rank, (chunk_id, score) in enumerate(scored[:top_n]):
        orig_rank = original_rank_map.get(chunk_id, -1)
        change = orig_rank - new_rank
        change_str = f"+{change}" if change > 0 else str(change)

        results.append(RerankResult(
            chunk_id=chunk_id,
            original_rank=orig_rank,
            new_rank=new_rank,
            cross_encoder_score=float(score),
            rank_change=change_str,
        ))

    elapsed_ms = int((time.time() - t0) * 1000)
    logger.info(
        "reranking_complete",
        input_count=len(pairs),
        output_count=len(results),
        elapsed_ms=elapsed_ms,
    )

    return results
