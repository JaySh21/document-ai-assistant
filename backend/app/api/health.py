"""GET /health — basic liveness + configuration check, used by Render and the frontend."""

from fastapi import APIRouter

from app.config import settings
from app.models.schemas import HealthResponse
from app.services.rag_pipeline import rag_pipeline

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Report service status, whether Gemini is configured, and index size.

    The frontend can use `gemini_configured` to show a helpful warning
    banner instead of letting the first chat request fail unexpectedly.
    """
    return HealthResponse(
        status="ok",
        gemini_configured=bool(settings.GEMINI_API_KEY),
        documents_indexed=rag_pipeline.document_count(),
    )
