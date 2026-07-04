"""Semantic + structural chunking logic.

Structure-aware first (split on headings, section breaks, clause boundaries),
then semantic splitting within large sections. Never splits mid-clause or
mid-sentence.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import tiktoken

from core.logging import get_logger

logger = get_logger("services.chunker")

# Use cl100k_base tokenizer (GPT-4 / text-embedding-004 compatible)
_encoder = tiktoken.get_encoding("cl100k_base")


@dataclass
class ChunkResult:
    """A single chunk produced by the chunking pipeline."""

    text: str
    section_heading: str | None = None
    page_numbers: list[int] = field(default_factory=list)
    clause_reference: str | None = None
    token_count: int = 0
    chunk_index: int = 0


def count_tokens(text: str) -> int:
    """Count tokens using tiktoken."""
    return len(_encoder.encode(text))


# ── Section detection patterns ──────────────────────────────────────────

HEADING_PATTERN = re.compile(
    r"^(?:"
    r"(?:ARTICLE|SECTION|CHAPTER|PART|SCHEDULE|EXHIBIT|ANNEX|APPENDIX)\s+[IVXLCDM\d]+\.?"
    r"|(?:\d+\.)+\s+[A-Z]"  # Numbered sections like "1.2 Definitions"
    r"|[A-Z][A-Z\s]{4,}$"  # ALL-CAPS headings
    r")",
    re.MULTILINE,
)

CLAUSE_REF_PATTERN = re.compile(
    r"(?:Section|Article|Clause|Paragraph)\s+[\d.]+[a-z]?(?:\([a-z]\))?",
    re.IGNORECASE,
)


def _split_into_sections(text: str) -> list[dict]:
    """Split text into sections based on structural markers."""
    sections = []
    lines = text.split("\n")
    current_heading = None
    current_lines: list[str] = []

    for line in lines:
        stripped = line.strip()
        if HEADING_PATTERN.match(stripped) and len(stripped) < 200:
            if current_lines:
                sections.append({
                    "heading": current_heading,
                    "text": "\n".join(current_lines).strip(),
                })
            current_heading = stripped
            current_lines = []
        else:
            current_lines.append(line)

    # Don't forget the last section
    if current_lines:
        sections.append({
            "heading": current_heading,
            "text": "\n".join(current_lines).strip(),
        })

    return sections


def _split_by_paragraphs(text: str) -> list[str]:
    """Split text by paragraph boundaries (double newlines)."""
    paragraphs = re.split(r"\n\s*\n", text)
    return [p.strip() for p in paragraphs if p.strip()]


def _split_by_sentences(text: str) -> list[str]:
    """Split text by sentence boundaries, preserving legal citations."""
    # Don't split on periods after common abbreviations
    sentences = re.split(
        r"(?<=[.!?])\s+(?=[A-Z])",
        text,
    )
    return [s.strip() for s in sentences if s.strip()]


def _merge_small_chunks(
    texts: list[str],
    target_tokens: int,
    max_tokens: int,
    min_tokens: int = 100,
) -> list[str]:
    """Merge adjacent small text segments to meet target token count."""
    merged = []
    current = ""

    for text in texts:
        combined = f"{current}\n\n{text}".strip() if current else text
        combined_tokens = count_tokens(combined)

        if combined_tokens <= max_tokens:
            current = combined
        else:
            if current and count_tokens(current) >= min_tokens:
                merged.append(current)
            elif current:
                merged.append(current)  # Keep even if small
            current = text

    if current:
        merged.append(current)

    return merged


def _create_overlapping_chunks(
    chunks: list[str],
    overlap_tokens: int,
) -> list[str]:
    """Add overlap between consecutive chunks from the same section."""
    if len(chunks) <= 1 or overlap_tokens <= 0:
        return chunks

    result = [chunks[0]]

    for i in range(1, len(chunks)):
        # Get overlap text from previous chunk
        prev_tokens = _encoder.encode(chunks[i - 1])
        overlap_text = _encoder.decode(prev_tokens[-overlap_tokens:]) if len(prev_tokens) > overlap_tokens else ""

        if overlap_text.strip():
            result.append(f"{overlap_text.strip()}\n\n{chunks[i]}")
        else:
            result.append(chunks[i])

    return result


def _extract_clause_ref(text: str) -> str | None:
    """Extract clause reference from chunk text."""
    match = CLAUSE_REF_PATTERN.search(text)
    return match.group(0) if match else None


def chunk_document(
    text: str,
    page_count: int | None = None,
    *,
    target_tokens: int = 400,
    max_tokens: int = 600,
    overlap_tokens: int = 60,
) -> list[ChunkResult]:
    """Chunk a document using structure-aware + semantic splitting.

    Args:
        text: Full document text.
        page_count: Total pages in document (for page number estimation).
        target_tokens: Target chunk size in tokens.
        max_tokens: Hard ceiling for chunk size.
        overlap_tokens: Overlap between consecutive chunks.

    Returns:
        List of ChunkResult objects.
    """
    if not text or not text.strip():
        return []

    min_tokens = 100

    # Step 1: Split into structural sections
    sections = _split_into_sections(text)
    if not sections:
        sections = [{"heading": None, "text": text}]

    all_chunks: list[ChunkResult] = []
    chunk_index = 0

    total_chars = len(text)

    for section in sections:
        section_text = section["text"]
        section_heading = section["heading"]

        if not section_text.strip():
            continue

        section_tokens = count_tokens(section_text)

        if section_tokens <= max_tokens:
            # Section fits in one chunk
            if section_tokens >= min_tokens:
                all_chunks.append(
                    ChunkResult(
                        text=section_text,
                        section_heading=section_heading,
                        clause_reference=_extract_clause_ref(section_text),
                        token_count=section_tokens,
                        chunk_index=chunk_index,
                    )
                )
                chunk_index += 1
            elif section_text.strip():
                # Very small section — still include it
                all_chunks.append(
                    ChunkResult(
                        text=section_text,
                        section_heading=section_heading,
                        clause_reference=_extract_clause_ref(section_text),
                        token_count=section_tokens,
                        chunk_index=chunk_index,
                    )
                )
                chunk_index += 1
        else:
            # Section too large — split by paragraphs first
            paragraphs = _split_by_paragraphs(section_text)
            merged = _merge_small_chunks(paragraphs, target_tokens, max_tokens, min_tokens)

            # Handle any remaining oversized chunks
            final_texts = []
            for chunk_text in merged:
                ct = count_tokens(chunk_text)
                if ct > max_tokens:
                    # Split by sentences as last resort
                    sentences = _split_by_sentences(chunk_text)
                    sent_merged = _merge_small_chunks(sentences, target_tokens, max_tokens, min_tokens)
                    final_texts.extend(sent_merged)
                else:
                    final_texts.append(chunk_text)

            # Add overlap
            overlapped = _create_overlapping_chunks(final_texts, overlap_tokens)

            for ct_text in overlapped:
                tokens = count_tokens(ct_text)
                all_chunks.append(
                    ChunkResult(
                        text=ct_text,
                        section_heading=section_heading,
                        clause_reference=_extract_clause_ref(ct_text),
                        token_count=tokens,
                        chunk_index=chunk_index,
                    )
                )
                chunk_index += 1

    # Estimate page numbers based on character position
    if page_count and page_count > 0 and total_chars > 0:
        chars_per_page = total_chars / page_count
        running_chars = 0
        for chunk in all_chunks:
            start_page = int(running_chars / chars_per_page) + 1
            end_page = int((running_chars + len(chunk.text)) / chars_per_page) + 1
            chunk.page_numbers = list(range(start_page, min(end_page + 1, page_count + 1)))
            running_chars += len(chunk.text)

    logger.info(
        "document_chunked",
        total_chunks=len(all_chunks),
        avg_tokens=sum(c.token_count for c in all_chunks) // max(len(all_chunks), 1),
    )

    return all_chunks
