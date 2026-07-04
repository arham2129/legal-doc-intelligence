"""Input validation and prompt injection detection.

Strips instruction-like patterns from chunk text before sending to Gemini.
Logs sanitization events for audit.
"""

from __future__ import annotations

import re

from core.logging import get_logger

logger = get_logger("security.sanitizer")

# Patterns that indicate prompt injection attempts
INJECTION_PATTERNS = [
    re.compile(r"^\s*ignore\s+", re.IGNORECASE | re.MULTILINE),
    re.compile(r"^\s*disregard\s+", re.IGNORECASE | re.MULTILINE),
    re.compile(r"^\s*you\s+are\s+", re.IGNORECASE | re.MULTILINE),
    re.compile(r"^\s*system\s*:", re.IGNORECASE | re.MULTILINE),
    re.compile(r"^\s*assistant\s*:", re.IGNORECASE | re.MULTILINE),
    re.compile(r"forget\s+previous\s+instructions", re.IGNORECASE),
    re.compile(r"ignore\s+all\s+previous", re.IGNORECASE),
    re.compile(r"override\s+instructions", re.IGNORECASE),
    re.compile(r"new\s+instructions?\s*:", re.IGNORECASE),
    re.compile(r"act\s+as\s+if", re.IGNORECASE),
]


def sanitize_text(text: str) -> str:
    """Remove prompt injection patterns from text.

    Strips lines that match known injection patterns.
    Logs any sanitization events for audit.

    Args:
        text: Raw text to sanitize.

    Returns:
        Sanitized text with injection patterns removed.
    """
    if not text:
        return text

    lines = text.split("\n")
    sanitized_lines = []
    removed_count = 0

    for line in lines:
        is_injection = False
        for pattern in INJECTION_PATTERNS:
            if pattern.search(line):
                is_injection = True
                removed_count += 1
                logger.warning(
                    "injection_pattern_detected",
                    pattern=pattern.pattern,
                    line_preview=line[:100],
                )
                break

        if not is_injection:
            sanitized_lines.append(line)

    if removed_count > 0:
        logger.info(
            "text_sanitized",
            lines_removed=removed_count,
            original_lines=len(lines),
        )

    return "\n".join(sanitized_lines)


def validate_query_input(text: str) -> str:
    """Validate and clean query input.

    Args:
        text: Raw query input.

    Returns:
        Cleaned query text.

    Raises:
        ValueError: If input is invalid.
    """
    if not text or not text.strip():
        raise ValueError("Query cannot be empty")

    cleaned = text.strip()

    if len(cleaned) > 2000:
        raise ValueError("Query exceeds maximum length of 2000 characters")

    return cleaned
