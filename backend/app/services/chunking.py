"""
Text chunking.

Splits page-level text into smaller overlapping chunks suitable for
embedding and retrieval. Each chunk carries metadata (page number, a
unique chunk id, and the source filename) so that later, when a chunk is
retrieved, we can cite exactly where it came from.
"""

from dataclasses import dataclass, field
from typing import List, Tuple

from langchain.text_splitter import RecursiveCharacterTextSplitter

from app.config import settings


@dataclass
class Chunk:
    """A single chunk of text with the metadata needed for citation."""

    chunk_id: str
    text: str
    page_number: int
    source_file: str
    metadata: dict = field(default_factory=dict)


class ChunkingService:
    """Wraps LangChain's RecursiveCharacterTextSplitter with page-aware metadata."""

    def __init__(self, chunk_size: int = None, chunk_overlap: int = None):
        self.chunk_size = chunk_size or settings.CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
            length_function=len,
        )

    def chunk_pages(
        self, pages: List[Tuple[int, str]], source_file: str
    ) -> List[Chunk]:
        """Split every page into overlapping chunks.

        Args:
            pages: list of (page_number, page_text) tuples from DocumentLoader.
            source_file: original filename, stored in each chunk's metadata.

        Returns:
            A flat list of Chunk objects across all pages, each with a
            globally unique chunk_id (e.g. "doc_p3_c0").
        """
        all_chunks: List[Chunk] = []
        global_index = 0

        for page_number, page_text in pages:
            page_splits = self.splitter.split_text(page_text)
            for local_index, text in enumerate(page_splits):
                chunk_id = f"p{page_number}_c{local_index}_{global_index}"
                all_chunks.append(
                    Chunk(
                        chunk_id=chunk_id,
                        text=text,
                        page_number=page_number,
                        source_file=source_file,
                        metadata={
                            "page_number": page_number,
                            "chunk_id": chunk_id,
                            "source_file": source_file,
                        },
                    )
                )
                global_index += 1

        return all_chunks
