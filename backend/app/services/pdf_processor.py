from dataclasses import dataclass
from pathlib import Path
import re
import fitz


class PDFExtractionError(Exception):
    """Raised when a PDF cannot be read or contains no extractable text."""


@dataclass
class ExtractedPage:
    page_number: int
    text: str
    word_count: int


@dataclass
class ExtractedDocument:
    page_count: int
    total_word_count: int
    pages: list[ExtractedPage]


def _clean_text(raw_text: str) -> str:
    text = raw_text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_text_from_pdf(file_path: Path) -> ExtractedDocument:
    """Extract readable text page-by-page from a PDF using PyMuPDF."""
    if not file_path.exists():
        raise PDFExtractionError("Uploaded PDF file was not found on disk.")

    try:
        doc = fitz.open(str(file_path))
    except Exception as exc:
        raise PDFExtractionError(
            "Unable to open PDF. The file may be corrupted or password-protected."
        ) from exc

    try:
        if doc.needs_pass:
            raise PDFExtractionError(
                "This PDF is password-protected. Please upload an unlocked PDF."
            )

        page_count = len(doc)
        if page_count == 0:
            raise PDFExtractionError("The uploaded PDF contains zero pages.")

        pages: list[ExtractedPage] = []
        total_words = 0

        for idx in range(page_count):
            page = doc.load_page(idx)
            cleaned = _clean_text(page.get_text("text") or "")
            if cleaned:
                words = len(cleaned.split())
                total_words += words
                pages.append(
                    ExtractedPage(
                        page_number=idx + 1,
                        text=cleaned,
                        word_count=words,
                    )
                )

        if not pages or total_words < 10:
            raise PDFExtractionError(
                "No extractable text found. This PDF appears to be scanned or image-based."
            )

        return ExtractedDocument(
            page_count=page_count,
            total_word_count=total_words,
            pages=pages,
        )
    finally:
        doc.close()
