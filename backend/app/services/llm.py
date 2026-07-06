"""
LLM service — Google Gemini 2.5 Flash integration.

Builds the grounded RAG prompt and talks to Gemini via the
`google-generativeai` SDK. Supports both a streamed generator (used by the
/chat SSE endpoint) and a plain synchronous call (used by tests / the
/chat/sync fallback).
"""

from typing import Dict, Generator, List

import google.generativeai as genai

from app.config import settings

SYSTEM_PROMPT = """You are a helpful AI assistant that answers questions about an uploaded document.

Answer ONLY using the provided context below. Do not use any outside knowledge.

If the answer cannot be found in the context, respond exactly with:
"I couldn't find this information in the uploaded document."

Never hallucinate or make up information that isn't in the context.
Be concise, accurate, and cite specific details from the context when relevant.
"""


class LLMConfigError(Exception):
    """Raised when Gemini cannot be used because the API key is missing/invalid."""


class LLMService:
    """Wraps the Gemini API for grounded, context-only question answering."""

    def __init__(self):
        self._configured = False
        if settings.GEMINI_API_KEY:
            genai.configure(api_key=settings.GEMINI_API_KEY)
            self._model = genai.GenerativeModel(settings.GEMINI_MODEL)
            self._configured = True
        else:
            self._model = None

    @property
    def is_configured(self) -> bool:
        return self._configured

    @staticmethod
    def build_prompt(question: str, context_chunks: List[Dict]) -> str:
        """Assemble the final prompt sent to Gemini from retrieved chunks."""
        if not context_chunks:
            context_text = "(No relevant context was found in the document.)"
        else:
            context_text = "\n\n".join(
                f"[Page {c['page_number']}] {c['text']}" for c in context_chunks
            )

        return (
            f"{SYSTEM_PROMPT}\n\n"
            f"--- CONTEXT FROM DOCUMENT ---\n{context_text}\n"
            f"--- END CONTEXT ---\n\n"
            f"Question: {question}\n\n"
            f"Answer:"
        )

    def stream_answer(
        self, question: str, context_chunks: List[Dict]
    ) -> Generator[str, None, None]:
        """Yield the answer token-by-token (chunk-by-chunk) as it streams from Gemini."""
        if not self._configured:
            raise LLMConfigError(
                "GEMINI_API_KEY is not configured on the server. "
                "Add it to backend/.env and restart the server."
            )

        prompt = self.build_prompt(question, context_chunks)
        response = self._model.generate_content(prompt, stream=True)

        for event in response:
            text = getattr(event, "text", None)
            if text:
                yield text

    def generate_answer(self, question: str, context_chunks: List[Dict]) -> str:
        """Non-streaming variant — returns the full answer as one string."""
        if not self._configured:
            raise LLMConfigError(
                "GEMINI_API_KEY is not configured on the server. "
                "Add it to backend/.env and restart the server."
            )

        prompt = self.build_prompt(question, context_chunks)
        response = self._model.generate_content(prompt)
        return response.text


# Module-level singleton.
llm_service = LLMService()
