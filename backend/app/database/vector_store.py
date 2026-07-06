"""
ChromaDB vector store wrapper.

Encapsulates all interaction with ChromaDB behind a small, purpose-built
interface (add_chunks / query / count / clear). This means the rest of the
app never imports chromadb directly, so the vector database could be
swapped out later (e.g. for Pinecone or FAISS) without touching any other
file.
"""

from typing import Dict, List

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import settings
from app.services.chunking import Chunk
from app.services.embeddings import embedding_service


class VectorStore:
    """Thin wrapper around a persistent ChromaDB collection."""

    def __init__(self):
        self.client = chromadb.PersistentClient(
            path=str(settings.CHROMA_PERSIST_DIR),
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(
            name=settings.CHROMA_COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    def add_chunks(self, chunks: List[Chunk]) -> None:
        """Embed and persist a batch of chunks into the collection."""
        if not chunks:
            return

        texts = [c.text for c in chunks]
        embeddings = embedding_service.embed_texts(texts)
        ids = [c.chunk_id for c in chunks]
        metadatas = [c.metadata for c in chunks]

        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
        )

    def query(self, question: str, top_k: int = None) -> List[Dict]:
        """Return the top_k most similar chunks to the question.

        Returns a list of dicts with keys: text, page_number, chunk_id,
        source_file, score (lower distance = more similar; we convert to a
        0-1 similarity score for readability on the frontend).
        """
        top_k = top_k or settings.TOP_K_RESULTS

        if self.count() == 0:
            return []

        query_embedding = embedding_service.embed_query(question)
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, self.count()),
        )

        matches = []
        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        for doc, meta, distance in zip(documents, metadatas, distances):
            similarity = max(0.0, 1 - distance)  # cosine distance -> similarity
            matches.append(
                {
                    "text": doc,
                    "page_number": meta.get("page_number"),
                    "chunk_id": meta.get("chunk_id"),
                    "source_file": meta.get("source_file"),
                    "score": round(similarity, 4),
                }
            )
        return matches

    def count(self) -> int:
        """Return how many chunks are currently indexed."""
        return self.collection.count()

    def clear(self) -> None:
        """Delete all indexed chunks (used before re-indexing a new document)."""
        self.client.delete_collection(settings.CHROMA_COLLECTION_NAME)
        self.collection = self.client.get_or_create_collection(
            name=settings.CHROMA_COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )


# Module-level singleton so the same persistent collection is reused
# across every request within the process.
vector_store = VectorStore()
