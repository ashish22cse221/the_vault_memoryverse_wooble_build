"""
MemoryVerse AI - Document Parsers
Handles extraction of raw text from PDFs, DOCX files, images (OCR), and URLs.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# PDF Parser (PyMuPDF)
# ---------------------------------------------------------------------------
def parse_pdf(path: str) -> str:
    """Extract all text from a PDF file using PyMuPDF.

    Args:
        path: Absolute or relative path to the PDF file.

    Returns:
        Concatenated text from all pages, separated by newlines.

    Raises:
        FileNotFoundError: If the file does not exist.
        RuntimeError: If PyMuPDF fails to open the file.
    """
    if not os.path.exists(path):
        raise FileNotFoundError(f"PDF not found: {path}")

    try:
        import fitz  # PyMuPDF

        doc = fitz.open(path)
        pages_text: list[str] = []

        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            text = page.get_text("text")
            if text.strip():
                pages_text.append(text.strip())

        doc.close()
        full_text = "\n\n".join(pages_text)
        logger.info("Parsed PDF '%s': %d chars from %d pages", path, len(full_text), len(pages_text))
        return full_text

    except ImportError:
        raise RuntimeError("PyMuPDF (fitz) is not installed. Run: pip install pymupdf")
    except Exception as exc:
        raise RuntimeError(f"Failed to parse PDF '{path}': {exc}") from exc


# ---------------------------------------------------------------------------
# DOCX Parser (python-docx)
# ---------------------------------------------------------------------------
def parse_docx(path: str) -> str:
    """Extract all text from a DOCX file using python-docx.

    Args:
        path: Absolute or relative path to the DOCX file.

    Returns:
        Text extracted from all paragraphs and table cells.

    Raises:
        FileNotFoundError: If the file does not exist.
        RuntimeError: If python-docx fails to open the file.
    """
    if not os.path.exists(path):
        raise FileNotFoundError(f"DOCX not found: {path}")

    try:
        from docx import Document

        document = Document(path)
        parts: list[str] = []

        # Extract paragraphs
        for para in document.paragraphs:
            text = para.text.strip()
            if text:
                parts.append(text)

        # Extract table cells
        for table in document.tables:
            for row in table.rows:
                row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_cells:
                    parts.append(" | ".join(row_cells))

        full_text = "\n".join(parts)
        logger.info("Parsed DOCX '%s': %d chars", path, len(full_text))
        return full_text

    except ImportError:
        raise RuntimeError("python-docx is not installed. Run: pip install python-docx")
    except Exception as exc:
        raise RuntimeError(f"Failed to parse DOCX '{path}': {exc}") from exc


# ---------------------------------------------------------------------------
# Image OCR Parser (pytesseract + Pillow)
# ---------------------------------------------------------------------------
def parse_image_ocr(path: str) -> str:
    """Extract text from an image file using Tesseract OCR via pytesseract.

    Preprocessing steps applied before OCR:
    - Convert to grayscale
    - Slight sharpening for better recognition

    Args:
        path: Absolute or relative path to the image file (PNG, JPG, TIFF, etc.)

    Returns:
        OCR-extracted text string.

    Raises:
        FileNotFoundError: If the file does not exist.
        RuntimeError: If pytesseract or Pillow is not installed / Tesseract binary missing.
    """
    if not os.path.exists(path):
        raise FileNotFoundError(f"Image not found: {path}")

    try:
        import pytesseract
        from PIL import Image, ImageFilter, ImageOps

        image = Image.open(path)

        # Preprocessing for better OCR accuracy
        image = ImageOps.exif_transpose(image)           # correct orientation
        image = image.convert("L")                        # grayscale
        image = image.filter(ImageFilter.SHARPEN)         # sharpen edges

        text = pytesseract.image_to_string(image, config="--psm 3")
        text = text.strip()
        logger.info("OCR on '%s': %d chars extracted", path, len(text))
        return text

    except ImportError as exc:
        raise RuntimeError(
            "pytesseract or Pillow not installed. Run: pip install pytesseract Pillow"
        ) from exc
    except Exception as exc:
        raise RuntimeError(f"OCR failed for '{path}': {exc}") from exc


# ---------------------------------------------------------------------------
# URL Scraper (requests + BeautifulSoup)
# ---------------------------------------------------------------------------
def scrape_url(url: str) -> str:
    """Fetch a web page and extract its readable text content.

    Args:
        url: The fully-qualified HTTP/HTTPS URL to scrape.

    Returns:
        Cleaned text content of the web page.

    Raises:
        ValueError: If the URL scheme is not http or https.
        RuntimeError: If the request fails or parsing fails.
    """
    if not url.startswith(("http://", "https://")):
        raise ValueError(f"Invalid URL scheme (must be http/https): {url}")

    try:
        import requests
        from bs4 import BeautifulSoup

        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0 Safari/537.36"
            )
        }

        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        # Remove script and style tags
        for tag in soup(["script", "style", "noscript", "nav", "footer", "header"]):
            tag.decompose()

        # Get text, collapse whitespace
        text = soup.get_text(separator="\n", strip=True)
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        full_text = "\n".join(lines)

        logger.info("Scraped URL '%s': %d chars", url, len(full_text))
        return full_text

    except ImportError as exc:
        raise RuntimeError(
            "requests or beautifulsoup4 not installed. Run: pip install requests beautifulsoup4"
        ) from exc
    except Exception as exc:
        raise RuntimeError(f"Failed to scrape URL '{url}': {exc}") from exc


# ---------------------------------------------------------------------------
# Dispatcher — choose parser based on file extension
# ---------------------------------------------------------------------------
def parse_file(path: str) -> str:
    """Dispatch to the correct parser based on the file extension.

    Supported formats:
    - .pdf  → PyMuPDF
    - .docx → python-docx
    - .doc  → python-docx (best-effort)
    - .png / .jpg / .jpeg / .tiff / .bmp / .webp → OCR

    Args:
        path: Path to the file to parse.

    Returns:
        Extracted text content.

    Raises:
        ValueError: If the file extension is unsupported.
        FileNotFoundError: If the file does not exist.
    """
    if not os.path.exists(path):
        raise FileNotFoundError(f"File not found: {path}")

    ext = Path(path).suffix.lower()

    parsers = {
        ".pdf": parse_pdf,
        ".docx": parse_docx,
        ".doc": parse_docx,
        ".txt": lambda file_path: Path(file_path).read_text(encoding="utf-8", errors="ignore"),
        ".md": lambda file_path: Path(file_path).read_text(encoding="utf-8", errors="ignore"),
    }

    image_extensions = {".png", ".jpg", ".jpeg", ".tiff", ".tif", ".bmp", ".webp", ".gif"}

    if ext in parsers:
        return parsers[ext](path)
    elif ext in image_extensions:
        return parse_image_ocr(path)
    else:
        raise ValueError(
            f"Unsupported file type '{ext}'. "
            f"Supported: PDF, DOCX, TXT, MD, PNG, JPG, JPEG, TIFF, BMP, WEBP"
        )
