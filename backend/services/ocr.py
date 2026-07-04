"""OCR service — Google Cloud Document AI (primary), Tesseract (fallback).

Extracts text from PDF/image documents. Falls back to Tesseract when
Document AI is not configured (GOOGLE_CLOUD_PROJECT not set).
"""

from __future__ import annotations

import io
from pathlib import Path

from PIL import Image

from config import settings
from core.logging import get_logger

logger = get_logger("services.ocr")


def extract_text_tesseract(file_path: str) -> tuple[str, int]:
    """Extract text using Tesseract OCR.

    Returns:
        Tuple of (extracted_text, page_count).
    """
    import pytesseract

    path = Path(file_path)
    mime_type = _guess_mime(path)

    if mime_type == "application/pdf":
        try:
            from pdf2image import convert_from_path

            images = convert_from_path(file_path)
            texts = []
            for img in images:
                texts.append(pytesseract.image_to_string(img))
            return "\n\n".join(texts), len(images)
        except ImportError:
            # pdf2image not installed — try direct text extraction
            return _extract_pdf_text(file_path)
    elif mime_type.startswith("image/"):
        img = Image.open(file_path)
        text = pytesseract.image_to_string(img)
        return text, 1
    else:
        return _extract_pdf_text(file_path)


def _extract_pdf_text(file_path: str) -> tuple[str, int]:
    """Extract text directly from PDF without OCR."""
    try:
        import fitz  # PyMuPDF

        doc = fitz.open(file_path)
        texts = []
        for page in doc:
            texts.append(page.get_text())
        page_count = len(doc)
        doc.close()
        return "\n\n".join(texts), page_count
    except ImportError:
        logger.warning("pymupdf_not_available", detail="Neither pdf2image nor PyMuPDF installed")
        return "", 0


def extract_text_documentai(file_path: str) -> tuple[str, int]:
    """Extract text using Google Cloud Document AI.

    Returns:
        Tuple of (extracted_text, page_count).
    """
    from google.cloud import documentai_v1 as documentai

    project_id = settings.GOOGLE_CLOUD_PROJECT
    location = "us"  # Document AI processor location

    client = documentai.DocumentProcessorServiceClient()

    # Read file
    with open(file_path, "rb") as f:
        content = f.read()

    mime_type = _guess_mime(Path(file_path))

    raw_document = documentai.RawDocument(content=content, mime_type=mime_type)

    # Use a general OCR processor — in production you'd configure a specific processor ID
    # For now, use batch processing endpoint
    name = f"projects/{project_id}/locations/{location}/processors/general"

    request = documentai.ProcessRequest(name=name, raw_document=raw_document)

    result = client.process_document(request=request)
    document = result.document

    return document.text, len(document.pages)


def extract_text(file_path: str) -> tuple[str, int]:
    """Extract text from a document file.

    Uses Document AI if configured, otherwise falls back to Tesseract.

    Returns:
        Tuple of (extracted_text, page_count).
    """
    if settings.GOOGLE_CLOUD_PROJECT:
        try:
            logger.info("ocr_using_documentai", file_path=file_path)
            text, pages = extract_text_documentai(file_path)
            logger.info("ocr_documentai_success", pages=pages, text_length=len(text))
            return text, pages
        except Exception as e:
            logger.warning(
                "ocr_documentai_failed_fallback_tesseract",
                error=str(e),
                file_path=file_path,
            )

    # Fallback to Tesseract / direct PDF extraction
    logger.info("ocr_using_tesseract", file_path=file_path)
    try:
        text, pages = extract_text_tesseract(file_path)
        logger.info("ocr_tesseract_success", pages=pages, text_length=len(text))
        return text, pages
    except Exception as e:
        logger.error("ocr_all_methods_failed", error=str(e), file_path=file_path)
        raise


def _guess_mime(path: Path) -> str:
    """Guess MIME type from file extension."""
    ext = path.suffix.lower()
    mime_map = {
        ".pdf": "application/pdf",
        ".tiff": "image/tiff",
        ".tif": "image/tiff",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    }
    return mime_map.get(ext, "application/octet-stream")
