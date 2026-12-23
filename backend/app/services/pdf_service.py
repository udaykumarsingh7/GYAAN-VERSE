import re
from dataclasses import dataclass

try:
    import pymupdf as fitz
except ImportError:  # pragma: no cover
    fitz = None  # type: ignore[assignment]


class PdfExtractionError(Exception):
    """Raised when a PDF is corrupted, empty, scanned, or exceeds page limits."""


@dataclass
class ExtractedChunk:
    chunk_index: int
    page_number: int
    content: str
    token_count: int


def sanitize_filename(filename: str) -> str:
    """Keep only safe filename characters and ensure .pdf extension."""
    cleaned = re.sub(r"[^a-zA-Z0-9._-]", "_", filename.strip())
    if not cleaned.lower().endswith(".pdf"):
        cleaned = f"{cleaned}.pdf"
    return cleaned[:120] or "document.pdf"


def validate_pdf_bytes(file_bytes: bytes) -> None:
    """Verify non-empty file with PDF magic header."""
    if not file_bytes:
        raise PdfExtractionError("The uploaded file is empty.")
    if not file_bytes.lstrip().startswith(b"%PDF-"):
        raise PdfExtractionError("File does not have a valid PDF signature.")


def extract_and_chunk_pdf(
    file_bytes: bytes,
    max_pages: int = 200,
    chunk_words: int = 600,
    overlap_words: int = 80,
) -> tuple[int, list[ExtractedChunk]]:
    """Extract text page-by-page with PyMuPDF and split into overlapping chunks."""
    if fitz is None:
        raise PdfExtractionError("PyMuPDF (fitz) is not installed on the server.")

    validate_pdf_bytes(file_bytes)

    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
    except Exception as exc:
        raise PdfExtractionError("The PDF file appears to be corrupted or unreadable.") from exc

    try:
        page_count = doc.page_count
        if page_count == 0:
            raise PdfExtractionError("The PDF contains zero pages.")
        if page_count > max_pages:
            raise PdfExtractionError(
                f"PDF has {page_count} pages, which exceeds the {max_pages}-page limit."
            )

        page_texts: list[tuple[int, str]] = []
        for idx in range(page_count):
            text = (doc.load_page(idx).get_text("text") or "").strip()
            if text:
                page_texts.append((idx + 1, text))

        if not page_texts:
            raise PdfExtractionError(
                "No extractable text found. Scanned or image-only PDFs are not supported yet."
            )

        chunks: list[ExtractedChunk] = []
        chunk_idx = 0
        step = max(1, chunk_words - overlap_words)

        for page_num, text in page_texts:
            words = text.split()
            for start in range(0, len(words), step):
                slice_words = words[start : start + chunk_words]
                if not slice_words:
                    continue
                content = " ".join(slice_words)
                chunks.append(
                    ExtractedChunk(
                        chunk_index=chunk_idx,
                        page_number=page_num,
                        content=content,
                        token_count=len(slice_words),
                    )
                )
                chunk_idx += 1
                if start + chunk_words >= len(words):
                    break

        return page_count, chunks
    finally:
        doc.close()
