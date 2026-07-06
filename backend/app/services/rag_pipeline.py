"""
RAG pipeline orchestrator.

This is the single place that wires together the individual services
(document loading, chunking, embedding/indexing, retrieval, and the LLM)
into the two high-level operations the API exposes: `ingest_document` and
`answer_question`. Keeping this orchestration separate from the services
themselves and from the API layer keeps each piece independently testable.
"""

from pathlib import Path
from typing import Dict, Generator, List, Tuple

from app.database.vector_store import vector_store
from app.services.chunking import ChunkingService
from app.services.document_loader import DocumentLoader
from app.services.llm import llm_service

chunking_service = ChunkingService()


class RAGPipeline:
    """Coordinates the full ingest -> retrieve -> generate pipeline."""

    def __init__(self):
        self.loader = DocumentLoader()
        self.chunker = chunking_service
        self.store = vector_store
        self.llm = llm_service

    def ingest_document(self, file_path: Path, filename: str) -> Tuple[int, int]:
        """Process an uploaded file end-to-end and index it for retrieval.

        Returns:
            (num_pages, num_chunks)
        """
        pages = self.loader.load(file_path)
        chunks = self.chunker.chunk_pages(pages, source_file=filename)

        # This assistant answers questions about the *current* document, so
        # we clear any previously indexed content before adding the new one.
        self.store.clear()
        self.store.add_chunks(chunks)

        return len(pages), len(chunks)

    def retrieve(self, question: str) -> List[Dict]:
        """Retrieve the most relevant chunks for a question."""
        return self.store.query(question)

    def stream_answer(self, question: str) -> Generator[Dict, None, None]:
        """Retrieve context, then stream the generated answer.

        Yields dicts of the shape {"type": "sources"|"token"|"done"|"error", ...}
        so the API layer can forward them directly as Server-Sent Events.
        """
        sources = self.retrieve(question)

        # Send sources first so the UI can render citation placeholders
        # immediately, before any answer text arrives.
        yield {"type": "sources", "sources": sources}

        try:
            for token in self.llm.stream_answer(question, sources):
                yield {"type": "token", "content": token}
        except Exception as exc:  # noqa: BLE001
            yield {"type": "error", "message": str(exc)}
            return

        yield {"type": "done"}

    def answer_sync(self, question: str) -> Dict:
        """Non-streaming answer, used by the /chat/sync fallback endpoint."""
        sources = self.retrieve(question)
        answer = self.llm.generate_answer(question, sources)
        return {"answer": answer, "sources": sources}

    def document_count(self) -> int:
        return self.store.count()


rag_pipeline = RAGPipeline()
