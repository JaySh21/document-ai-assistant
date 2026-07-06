"""
Application configuration.

All environment-dependent settings live here so the rest of the codebase
never touches `os.environ` directly. This keeps configuration centralized,
testable, and easy to override (e.g. in unit tests or different deployment
environments).
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load variables from a .env file into the process environment.
# In production (Render, Docker, etc.) real environment variables are
# injected by the platform and this call is a harmless no-op if no
# .env file is present.
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings:
    """Strongly-typed application settings.

    Instantiated once as a module-level singleton (`settings`) and imported
    wherever configuration values are needed.
    """

    # --- Google Gemini ---
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    # --- Embeddings ---
    EMBEDDING_MODEL_NAME: str = os.getenv(
        "EMBEDDING_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2"
    )

    # --- Chunking ---
    CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "500"))
    CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "100"))

    # --- Retrieval ---
    TOP_K_RESULTS: int = int(os.getenv("TOP_K_RESULTS", "5"))

    # --- Storage paths ---
    UPLOAD_DIR: Path = BASE_DIR / "uploads"
    CHROMA_PERSIST_DIR: Path = BASE_DIR / "chroma_db"
    CHROMA_COLLECTION_NAME: str = os.getenv("CHROMA_COLLECTION_NAME", "documents")

    # --- Upload limits ---
    MAX_FILE_SIZE_MB: int = int(os.getenv("MAX_FILE_SIZE_MB", "20"))
    ALLOWED_EXTENSIONS: tuple = (".pdf", ".txt")

    # --- CORS ---
    CORS_ORIGINS: list = os.getenv("CORS_ORIGINS", "*").split(",")

    def validate(self) -> list:
        """Return a list of human-readable configuration problems, if any.

        Called at startup so misconfiguration (e.g. missing API key) is
        surfaced immediately with a clear message rather than failing
        confusingly on the first chat request.
        """
        problems = []
        if not self.GEMINI_API_KEY:
            problems.append(
                "GEMINI_API_KEY is not set. Add it to your .env file. "
                "Get a free key at https://aistudio.google.com/app/apikey"
            )
        return problems


settings = Settings()

# Ensure runtime directories exist on import.
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
settings.CHROMA_PERSIST_DIR.mkdir(parents=True, exist_ok=True)
