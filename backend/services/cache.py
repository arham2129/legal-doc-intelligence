"""Redis caching for embeddings and query results."""

from __future__ import annotations

import hashlib
import json

import redis

from config import settings
from core.logging import get_logger

logger = get_logger("services.cache")


def _get_redis():
    """Get Redis client."""
    return redis.from_url(settings.REDIS_URL, decode_responses=True)


def _make_cache_key(prefix: str, *parts: str) -> str:
    """Generate a cache key from parts."""
    raw = ":".join(parts)
    hashed = hashlib.sha256(raw.encode()).hexdigest()[:32]
    return f"{prefix}:{hashed}"


def get_cached_query(
    question: str,
    document_ids: list[str] | None = None,
    max_sources: int = 10,
) -> dict | None:
    """Get cached query result if available."""
    try:
        r = _get_redis()
        doc_key = ",".join(sorted(document_ids or []))
        key = _make_cache_key("query", question, doc_key, str(max_sources))
        cached = r.get(key)
        if cached:
            logger.info("cache_hit", key=key)
            return json.loads(cached)
    except Exception as e:
        logger.warning("cache_get_error", error=str(e))
    return None


def set_cached_query(
    question: str,
    document_ids: list[str] | None = None,
    max_sources: int = 10,
    result: dict = None,
    ttl_seconds: int = 86400,
) -> None:
    """Cache a query result."""
    if result is None:
        return
    try:
        r = _get_redis()
        doc_key = ",".join(sorted(document_ids or []))
        key = _make_cache_key("query", question, doc_key, str(max_sources))
        r.setex(key, ttl_seconds, json.dumps(result, default=str))
        logger.info("cache_set", key=key, ttl=ttl_seconds)
    except Exception as e:
        logger.warning("cache_set_error", error=str(e))


def get_cached_embedding(text_hash: str) -> list[float] | None:
    """Get cached embedding by text hash."""
    try:
        r = _get_redis()
        key = f"emb:{text_hash}"
        cached = r.get(key)
        if cached:
            return json.loads(cached)
    except Exception as e:
        logger.warning("cache_embedding_get_error", error=str(e))
    return None


def set_cached_embedding(text_hash: str, embedding: list[float], ttl_seconds: int = 604800) -> None:
    """Cache an embedding (default TTL: 7 days)."""
    try:
        r = _get_redis()
        key = f"emb:{text_hash}"
        r.setex(key, ttl_seconds, json.dumps(embedding))
    except Exception as e:
        logger.warning("cache_embedding_set_error", error=str(e))


def invalidate_query_cache() -> None:
    """Invalidate all cached query results."""
    try:
        r = _get_redis()
        keys = r.keys("query:*")
        if keys:
            r.delete(*keys)
            logger.info("query_cache_invalidated", count=len(keys))
    except Exception as e:
        logger.warning("cache_invalidate_error", error=str(e))
