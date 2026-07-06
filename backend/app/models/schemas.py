"""
Pydantic models describing the shape of every API request and response.

Using explicit schemas gives us automatic request validation, OpenAPI docs
generation (visible at /docs), and a single documented contract between the
frontend and backend.
"""

from typing import List, Optional

from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    """Response returned after a document has been ingested."""

    success: bool
    filename: str
    pages: int
    chunks: int
    message: str = "Document processed successfully."


class ChatRequest(BaseModel):
    """Incoming question from the user."""

    question: str = Field(..., min_length=1, max_length=2000)
    session_id: Optional[str] = Field(
        default="default",
        description="Identifier used to keep separate conversation histories.",
    )


class SourceChunk(BaseModel):
    """A single retrieved chunk returned alongside an answer as a citation."""

    page: int
    chunk_id: str
    text: str
    source_file: str
    score: Optional[float] = None


class ChatResponse(BaseModel):
    """Non-streaming chat response (used by the /chat/sync fallback endpoint)."""

    answer: str
    sources: List[SourceChunk]


class HealthResponse(BaseModel):
    status: str
    gemini_configured: bool
    documents_indexed: int


class ErrorResponse(BaseModel):
    """Standard error envelope returned for all handled exceptions."""

    success: bool = False
    error: str
    detail: Optional[str] = None
