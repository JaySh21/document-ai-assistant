"""
Embedding generation.

Uses a local Sentence-Transformers model (all-MiniLM-L6-v2) so that
embedding generation is completely free and runs on CPU with no external
API calls. The model is loaded once and cached as a singleton because
loading it from disk/HuggingFace cache takes a couple of seconds.
"""

from functools import lru_cache
from typing import List

from sentence_transformers import SentenceTransformer

from app.config import settings


class EmbeddingService:
    """Generates dense vector embeddings for text using a local model."""

    def __init__(self, model_name: str = None):
        self.model_name = model_name or settings.EMBEDDING_MODEL_NAME
        self._model = self._load_model(self.model_name)

    @staticmethod
    @lru_cache(maxsize=1)
    def _load_model(model_name: str) -> SentenceTransformer:
        """Load (and cache) the sentence-transformers model.

        lru_cache ensures the (relatively expensive) model load happens
        exactly once per process, no matter how many EmbeddingService
        instances are created.
        """
        return SentenceTransformer(model_name)

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Embed a batch of texts. Used when indexing document chunks."""
        if not texts:
            return []
        embeddings = self._model.encode(
            texts, show_progress_bar=False, convert_to_numpy=True
        )
        return embeddings.tolist()

    def embed_query(self, query: str) -> List[float]:
        """Embed a single query string. Used at retrieval time."""
        embedding = self._model.encode([query], show_progress_bar=False)[0]
        return embedding.tolist()


# Module-level singleton so the model is loaded once for the whole app.
embedding_service = EmbeddingService()
