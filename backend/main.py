"""
Application entrypoint.

Creates the FastAPI app, wires up CORS, registers routers, and installs
global exception handlers so every error the API returns has a consistent
JSON shape ({"success": false, "error": "..."}) regardless of where it
was raised.

Run locally with:
    uvicorn main:app --reload --port 8000
"""

import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import chat, health, upload
from app.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("document_ai_assistant")

app = FastAPI(
    title="Document AI Assistant",
    description=(
        "A Retrieval-Augmented Generation (RAG) API that lets you upload a "
        "PDF/TXT document and ask grounded questions about it, powered by "
        "Google Gemini 2.5 Flash."
    ),
    version="1.0.0",
)

# --- CORS ---
# Allows the deployed Vercel frontend (and localhost during development)
# to call this API from the browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Routers ---
app.include_router(health.router, tags=["Health"])
app.include_router(upload.router, tags=["Upload"])
app.include_router(chat.router, tags=["Chat"])


# --- Global exception handlers ---
# These guarantee that ANY error (validation, HTTP, or unhandled) reaches
# the frontend as consistent JSON, which makes frontend error handling
# simple and predictable.

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "error": exc.detail},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception while processing %s", request.url)
    return JSONResponse(
        status_code=500,
        content={"success": False, "error": "Internal server error.", "detail": str(exc)},
    )


@app.on_event("startup")
async def startup_event():
    """Log configuration problems (e.g. missing API key) loudly at startup."""
    problems = settings.validate()
    if problems:
        for p in problems:
            logger.warning("CONFIG WARNING: %s", p)
    else:
        logger.info("Configuration OK. Gemini model: %s", settings.GEMINI_MODEL)


@app.get("/", tags=["Root"])
async def root():
    """Simple landing route so hitting the base URL doesn't 404."""
    return {
        "name": "Document AI Assistant API",
        "docs": "/docs",
        "health": "/health",
    }
