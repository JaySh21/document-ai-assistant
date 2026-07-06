"""
Document loading and text extraction.

Responsible for turning an uploaded file on disk into a list of
`(page_number, text)` tuples. Keeping page numbers at this stage is what
lets us attach accurate citations later in the pipeline.
"""

from pathlib import Path
from typing import List, Tuple

from pypdf import PdfReader
from pypdf.errors import PdfReadError


class DocumentLoadError(Exception):
    """Raised when a document cannot be parsed or contains no extractable text."""


class DocumentLoader:
    """Extracts raw text (per page) from PDF or TXT files."""

    @staticmethod
    def load(file_path: Path) -> List[Tuple[int, str]]:
        """Load a document and return a list of (page_number, text) tuples.

        Page numbers are 1-indexed. TXT files are treated as a single
        "page" (page 1) since there is no native pagination concept.

        Raises:
            DocumentLoadError: if the file type is unsupported, the file is
                corrupted, or no text could be extracted at all.
        """
        suffix = file_path.suffix.lower()

        if suffix == ".pdf":
            return DocumentLoader._load_pdf(file_path)
        elif suffix == ".txt":
            return DocumentLoader._load_txt(file_path)
        else:
            raise DocumentLoadError(f"Unsupported file type: {suffix}")

    @staticmethod
    def _load_pdf(file_path: Path) -> List[Tuple[int, str]]:
        try:
            reader = PdfReader(str(file_path))
        except PdfReadError as exc:
            raise DocumentLoadError(f"Invalid or corrupted PDF file: {exc}") from exc
        except Exception as exc:  # noqa: BLE001 - surface any parser failure cleanly
            raise DocumentLoadError(f"Failed to open PDF: {exc}") from exc

        if len(reader.pages) == 0:
            raise DocumentLoadError("The PDF has no pages.")

        pages: List[Tuple[int, str]] = []
        for i, page in enumerate(reader.pages, start=1):
            try:
                text = page.extract_text() or ""
            except Exception:  # noqa: BLE001 - a single bad page shouldn't kill ingestion
                text = ""
            if text.strip():
                pages.append((i, text))

        if not pages:
            raise DocumentLoadError(
                "No extractable text found in the PDF. It may be a scanned "
                "image without OCR text."
            )
        return pages

    @staticmethod
    def _load_txt(file_path: Path) -> List[Tuple[int, str]]:
        try:
            text = file_path.read_text(encoding="utf-8", errors="ignore")
        except Exception as exc:  # noqa: BLE001
            raise DocumentLoadError(f"Failed to read text file: {exc}") from exc

        if not text.strip():
            raise DocumentLoadError("The uploaded text file is empty.")

        return [(1, text)]
