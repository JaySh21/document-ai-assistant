"""
POST /upload — accept a PDF or TXT file, run it through the RAG ingestion
pipeline, and return how many pages/chunks were indexed.
"""

import uuid
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.config import settings
from app.models.schemas import UploadResponse
from app.services.document_loader import DocumentLoadError
from app.services.rag_pipeline import rag_pipeline

router = APIRouter()


def _validate_upload(file: UploadFile) -> str:
    """Validate extension and return the lowercase suffix, or raise HTTP 400."""
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Unsupported file type '{suffix}'. "
                f"Allowed types: {', '.join(settings.ALLOWED_EXTENSIONS)}"
            ),
        )
    return suffix


@router.post("/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)) -> UploadResponse:
    """Upload and index a document for question answering.

    Steps:
    1. Validate the file extension and size.
    2. Save it to disk under a unique name (avoids collisions).
    3. Run it through the RAG pipeline (extract -> chunk -> embed -> store).
    4. Return page/chunk counts.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file was provided.")

    suffix = _validate_upload(file)

    # Read into memory first so we can enforce the size limit before writing to disk.
    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")

    size_mb = len(contents) / (1024 * 1024)
    if size_mb > settings.MAX_FILE_SIZE_MB:
        raise HTTPException(
            status_code=400,
            detail=(
                f"File too large ({size_mb:.1f} MB). "
                f"Maximum allowed size is {settings.MAX_FILE_SIZE_MB} MB."
            ),
        )

    unique_name = f"{uuid.uuid4().hex}{suffix}"
    destination = settings.UPLOAD_DIR / unique_name

    try:
        with open(destination, "wb") as f:
            f.write(contents)

        num_pages, num_chunks = rag_pipeline.ingest_document(
            destination, filename=file.filename
        )
    except DocumentLoadError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=500, detail=f"Failed to process document: {exc}"
        ) from exc
    finally:
        # Clean up the raw uploaded file — its text has already been
        # extracted and persisted in the vector store, so we don't need
        # to keep the original around on disk.
        if destination.exists():
            destination.unlink(missing_ok=True)

    return UploadResponse(
        success=True,
        filename=file.filename,
        pages=num_pages,
        chunks=num_chunks,
    )
