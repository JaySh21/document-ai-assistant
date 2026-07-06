# 📄 Document AI Assistant

A full-stack **RAG (Retrieval-Augmented Generation)** app. Upload a PDF or TXT file, then ask questions about it — answers are generated **only** from the document's content, streamed in real time, with page-level citations for every answer.

Built with FastAPI + React, local embeddings (no paid embedding API), ChromaDB for vector storage, and Google Gemini 2.5 Flash for generation.

---

## Table of Contents

- [Tech Stack](#tech-stack)
- [How It Works (RAG Pipeline)](#how-it-works-rag-pipeline)
- [Chunking Strategy](#chunking-strategy)
- [Embedding Strategy](#embedding-strategy)
- [Retrieval / Vector Search](#retrieval--vector-search)
- [Folder Structure](#folder-structure)
- [API Reference](#api-reference)
- [Running Locally](#running-locally)
- [Environment Variables](#environment-variables)
- [Running with Docker](#running-with-docker)
- [Deployment (Free)](#deployment-free)
- [Testing](#testing)
- [Known Limitations](#known-limitations)
- [Future Improvements](#future-improvements)

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 18 + Vite + Tailwind CSS + Axios + react-markdown |
| Backend | FastAPI (Python 3.12) |
| Chunking | LangChain `RecursiveCharacterTextSplitter` |
| Embeddings | `sentence-transformers` — `all-MiniLM-L6-v2` (runs locally, free, CPU) |
| Vector DB | ChromaDB (persistent local storage, cosine similarity) |
| LLM | Google Gemini 2.5 Flash (`google-generativeai` SDK) |
| Document parsing | PyPDF |
| Deployment | Render (backend, Docker) + Vercel (frontend) — both free tier |

---

## How It Works (RAG Pipeline)

```
POST /upload
  file → DocumentLoader (PyPDF) → per-page text
       → ChunkingService (500 chars, 100 overlap, page-aware)
       → EmbeddingService (all-MiniLM-L6-v2, local)
       → VectorStore.add_chunks() → ChromaDB (persisted, previous doc cleared first)
  → returns { success, filename, pages, chunks }

POST /chat  (Server-Sent Events stream)
  question → VectorStore.query() → top-5 similar chunks (cosine similarity)
           → { type: "sources", sources: [...] }   sent immediately
           → LLMService.build_prompt() → Gemini (streamed)
           → { type: "token", content: "..." }     sent repeatedly
           → { type: "done" }                       sent at the end
```

The whole thing is orchestrated by a single class, `RAGPipeline` (`backend/app/services/rag_pipeline.py`), which wires together the loader, chunker, vector store, and LLM service. The API layer never talks to Chroma or Gemini directly — it only calls `rag_pipeline`.

**Note:** this assistant is scoped to one document at a time — uploading a new file clears the previous one from the vector store (`store.clear()` in `ingest_document`). This keeps retrieval simple and avoids mixing answers across unrelated documents.

## Chunking Strategy

Implemented in `backend/app/services/chunking.py`:

- Each PDF page is split independently using LangChain's `RecursiveCharacterTextSplitter`, which tries to break on paragraph → sentence → space boundaries (in that order) rather than cutting mid-sentence.
- **Chunk size: 500 characters, overlap: 100 characters** — overlap ensures a sentence spanning a chunk boundary isn't lost from either chunk's context.
- TXT files are treated as a single page (page 1), since plain text has no native pagination.
- Every chunk keeps three pieces of metadata: `page_number`, a unique `chunk_id` (format `p{page}_c{local_index}_{global_index}`, e.g. `p3_c0_14`), and `source_file`. This is what makes citations possible later — each chunk knows exactly where it came from.

## Embedding Strategy

Implemented in `backend/app/services/embeddings.py`:

- Uses `sentence-transformers/all-MiniLM-L6-v2` — a small (~80MB), fast, free model that runs entirely on CPU, so there's no per-request cost or external API call for embeddings.
- The model is loaded once per process (`@lru_cache`) and reused as a singleton across every request, avoiding the multi-second reload cost on each call.
- Same model is used both to embed document chunks at upload time and to embed the user's question at query time, so both vectors live in the same embedding space and are directly comparable.

## Retrieval / Vector Search

Implemented in `backend/app/database/vector_store.py`:

- ChromaDB is configured with `hnsw:space: cosine`, so similarity search uses cosine distance.
- Uses a `PersistentClient`, so the index survives process restarts (as long as the underlying disk isn't wiped — see [Known Limitations](#known-limitations)).
- On each question, the top **5** most similar chunks are retrieved (`TOP_K_RESULTS=5`, configurable via `.env`). Chroma's raw cosine *distance* is converted to a 0–1 *similarity* score (`1 - distance`) before being returned to the frontend, so it reads intuitively (higher = more relevant).
- Retrieved chunks are passed to Gemini **as the only source of truth** — the system prompt explicitly instructs the model to answer only from that context and to say *"I couldn't find this information in the uploaded document"* if the answer isn't there, rather than guessing.

---

## Folder Structure

```
document-ai-assistant/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── upload.py        # POST /upload
│   │   │   ├── chat.py          # POST /chat (SSE stream) + POST /chat/sync
│   │   │   └── health.py        # GET /health
│   │   ├── services/
│   │   │   ├── document_loader.py   # PDF/TXT → (page_number, text) tuples
│   │   │   ├── chunking.py          # RecursiveCharacterTextSplitter + metadata
│   │   │   ├── embeddings.py        # all-MiniLM-L6-v2 wrapper (singleton)
│   │   │   ├── llm.py               # Gemini prompt building + streaming
│   │   │   └── rag_pipeline.py      # Orchestrates ingest + retrieve + generate
│   │   ├── database/
│   │   │   └── vector_store.py      # ChromaDB wrapper (add/query/count/clear)
│   │   ├── models/
│   │   │   └── schemas.py           # Pydantic request/response models
│   │   └── config.py                # Centralized settings, loaded from .env
│   ├── tests/                       # pytest: health, upload, chat
│   ├── uploads/                     # Temp storage during ingestion (cleared after processing)
│   ├── chroma_db/                   # Persistent vector DB (gitignored)
│   ├── main.py                      # FastAPI app entrypoint
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── UploadPanel.jsx      # Drag & drop upload + progress
│   │   │   ├── ChatPanel.jsx        # Chat interface, streaming display
│   │   │   ├── ChatMessage.jsx      # Single message bubble (markdown rendered)
│   │   │   ├── SourceCitations.jsx  # Expandable citation list per answer
│   │   │   └── Header.jsx           # Dark mode toggle, clear chat
│   │   ├── hooks/useDarkMode.js
│   │   ├── api/client.js            # Axios instance + SSE stream parser
│   │   └── App.jsx
│   ├── package.json
│   ├── Dockerfile
│   ├── nginx.conf
│   └── vercel.json
└── docker-compose.yml
```

---

## API Reference

Interactive Swagger docs are auto-generated by FastAPI at `/docs` on the running backend.

### `POST /upload`
Multipart form upload, field name `file` (PDF or TXT).

```json
// Response
{
  "success": true,
  "filename": "handbook.pdf",
  "pages": 15,
  "chunks": 83,
  "message": "Document processed successfully."
}
```

### `POST /chat`
Streams the answer as Server-Sent Events.

```json
// Request
{ "question": "What is the notice period?" }
```
```
// SSE stream (data: lines)
data: {"type": "sources", "sources": [{"text": "...", "page_number": 3, "chunk_id": "p3_c0_14", "source_file": "handbook.pdf", "score": 0.82}, ...]}
data: {"type": "token", "content": "The"}
data: {"type": "token", "content": " notice"}
...
data: {"type": "done"}
```

### `POST /chat/sync`
Non-streaming fallback — same input, returns the complete answer as one JSON object (used by tests / simple clients).

```json
{
  "answer": "The notice period is 30 days.",
  "sources": [
    { "page": 3, "chunk_id": "p3_c0_14", "text": "...", "source_file": "handbook.pdf", "score": 0.82 }
  ]
}
```

### `GET /health`
```json
{ "status": "ok", "gemini_configured": true, "documents_indexed": 83 }
```

---

## Running Locally

### Backend
```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
cp .env.example .env         # then add your GEMINI_API_KEY
uvicorn main:app --reload
```
Backend runs at `http://localhost:8000` (docs at `/docs`).

### Frontend
```bash
cd frontend
npm install
npm run dev
```
Frontend runs at `http://localhost:5173`.

---

## Environment Variables

**backend/.env**
```
GEMINI_API_KEY=your_gemini_api_key_here     # https://aistudio.google.com/app/apikey
GEMINI_MODEL=gemini-2.5-flash
EMBEDDING_MODEL_NAME=sentence-transformers/all-MiniLM-L6-v2
CHUNK_SIZE=500
CHUNK_OVERLAP=100
TOP_K_RESULTS=5
MAX_FILE_SIZE_MB=20
CHROMA_COLLECTION_NAME=documents
CORS_ORIGINS=http://localhost:5173,https://your-frontend.vercel.app
```

**frontend/.env**
```
VITE_API_URL=https://your-backend.onrender.com   # leave unset for local dev
```

---

## Running with Docker

```bash
cp backend/.env.example backend/.env   # add your GEMINI_API_KEY
docker compose up --build
```
- Frontend: `http://localhost:3000`
- Backend: `http://localhost:8000/docs`

---

## Deployment (Free)

- **Backend → Render**: New Web Service → Docker runtime → Root Directory `backend` → add all env vars above → deploy.
- **Frontend → Vercel**: New Project → Root Directory `frontend` → add `VITE_API_URL` pointing to the Render URL → deploy.
- Update `CORS_ORIGINS` on Render to include the live Vercel URL once deployed.

---

## Testing

```bash
cd backend
pytest
```
Covers `/health`, `/upload` (valid file, wrong extension, empty file), and `/chat` (missing document, basic Q&A flow).

---

## Known Limitations

- **Single active document**: uploading a new file clears the previous one from the vector store — this app answers questions about one document at a time, not a multi-document library.
- **Free-tier hosting caveats**: Render's free tier spins down after inactivity (first request after idling takes 30–60s) and has no persistent disk, so the indexed document is lost on restart/redeploy — re-upload after a cold start.
- **Scanned PDFs**: text extraction relies on PyPDF; scanned/image-only PDFs with no embedded text layer will fail to ingest (no OCR is performed).

## Future Improvements

- Multi-document support with per-document collections/namespaces
- OCR fallback for scanned PDFs
- Conversation memory across turns (currently each question is answered independently)
- Persistent object storage (S3/Supabase) so uploads survive redeploys on free hosting
