"""Batch embedding via Google text-embedding-004.

Checks GEMINI_API_KEY at request time, not import time.
"""

from __future__ import annotations

import hashlib
import time

from core.exceptions import NotConfiguredError
from core.logging import get_logger
from config import settings

logger = get_logger("services.embedder")


def _check_api_key() -> None:
    """Check that GEMINI_API_KEY is configured."""
    if settings.GEMINI_API_KEY is None:
        raise NotConfiguredError(
            detail="Embedding API not configured. Set GEMINI_API_KEY.",
            code="EMBEDDING_NOT_CONFIGURED",
        )


def compute_embedding_hash(text: str) -> str:
    """Compute SHA-256 hash of text for cache deduplication."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def embed_texts(
    texts: list[str],
    batch_size: int = 100,
) -> list[list[float]]:
    """Embed a list of texts using Google text-embedding-004.

    Args:
        texts: List of text strings to embed.
        batch_size: Number of texts per API call.

    Returns:
        List of embedding vectors (768-dim floats).
    """
    _check_api_key()

    from google import genai

    client = genai.Client(api_key=settings.GEMINI_API_KEY)

    all_embeddings: list[list[float]] = []

    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        retries = 0
        max_retries = 3
        backoff = 1.0

        while retries < max_retries:
            try:
                result = client.models.embed_content(
                    model="text-embedding-004",
                    contents=batch,
                )
                # Extract embeddings from response
                batch_embeddings = [e.values for e in result.embeddings]
                all_embeddings.extend(batch_embeddings)

                logger.info(
                    "batch_embedded",
                    batch_index=i // batch_size,
                    batch_size=len(batch),
                    total=len(texts),
                )
                break
            except Exception as e:
                retries += 1
                if retries >= max_retries:
                    logger.error(
                        "embedding_failed_after_retries",
                        error=str(e),
                        batch_index=i // batch_size,
                    )
                    raise
                logger.warning(
                    "embedding_retry",
                    error=str(e),
                    retry=retries,
                    backoff_s=backoff,
                )
                time.sleep(backoff)
                backoff *= 2

    return all_embeddings


def embed_query(query: str) -> list[float]:
    """Embed a single query string.

    Returns:
        Embedding vector (768-dim floats).
    """
    _check_api_key()

    from google import genai

    client = genai.Client(api_key=settings.GEMINI_API_KEY)

    result = client.models.embed_content(
        model="text-embedding-004",
        contents=[query],
    )

    return result.embeddings[0].values
