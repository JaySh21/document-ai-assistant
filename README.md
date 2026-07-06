# 📄 Document AI Assistant

A full-stack **Retrieval-Augmented Generation (RAG)** application. Upload a PDF or TXT document, and ask grounded questions about it — answers are generated **only** from your document's content, with page-level citations, in real time.

Built as a production-style reference implementation: FastAPI backend, React frontend, local embeddings, ChromaDB vector storage, and Google Gemini 2.5 Flash for generation — all runnable on free tiers.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Architecture](#architecture)
- [Folder Structure](#folder-structure)
- [Tech Stack](#tech-stack)
- [Installation](#installation)
- [Environment Variables](#environment-variables)
- [Running the Backend](#running-the-backend)
- [Running the Frontend](#running-the-frontend)
- [Running with Docker](#running-with-docker)
- [API Documentation](#api-documentation)
- [The RAG Pipeline](#the-rag-pipeline)
- [Chunking Strategy](#chunking-strategy)
- [Embedding Strategy](#embedding-strategy)
- [Vector Search](#vector-search)
- [Deployment](#deployment)
- [Testing](#testing)
- [Screenshots](#screenshots)
- [Future Improvements](#future-improvements)

---

## Project Overview

Traditional chatbots hallucinate when asked about content they weren't trained on. This app solves that with RAG:

1. A document is **chunked** and turned into **embeddings**.
2. Those embeddings are stored in a **vector database**.
3. When you ask a question, the app **retrieves only the most relevant chunks** from your document.
4. Those chunks — and only those chunks — are sent to the LLM as context.
5. The LLM answers **strictly from that context**, and refuses to guess if the answer isn't there.
6. Every answer is accompanied by **citations** showing exactly which page and chunk it came from.

This means: no hallucination, full traceability, and answers you can verify.

## Architecture

```
┌──────────────────┐        HTTPS         ┌───────────────────────────────┐
│                  │  ───────────────────▶ │                               │
│   React Frontend │                        │        FastAPI Backend        │
│   (Vite + Tailwind) ◀────  SSE stream ─── │                               │
└──────────────────┘                        └───────────────┬───────────────┘
                                                              │
                              ┌───────────────────────────────┼───────────────────────────────┐
                              ▼                               ▼                               ▼
                   ┌────────────────────┐        ┌─────────────────────┐        ┌──────────────────────┐
                   │  Document Loader    │        │   Embedding Model    │        │   Google Gemini API   │
                   │  (PyPDF / TXT)      │        │ (all-MiniLM-L6-v2,   │        │   (2.5 Flash)         │
                   │  → page-aware text  │        │  runs locally)       │        │   Grounded generation │
                   └─────────┬──────────┘        └──────────┬───────────┘        └───────────▲──────────┘
                             │                                │                                │
                             ▼                                ▼                                │
                   ┌────────────────────┐        ┌─────────────────────┐                       │
                   │  Chunking Service   │───────▶│      ChromaDB        │───── top-k chunks ───┘
                   │ (Recursive splitter,│        │  (persistent local   │
                   │  500/100 overlap)   │        │   vector store)      │
                   └────────────────────┘        └─────────────────────┘
```

**Request flow:**

- `POST /upload` → Document Loader → Chunking Service → Embedding Model → ChromaDB
- `POST /chat` → ChromaDB similarity search → top-k chunks → Gemini prompt → streamed tokens → Frontend

## Folder Structure

```
document-ai-assistant/
├── backend/
│   ├── app/
│   │   ├── api/                 # FastAPI route handlers
│   │   │   ├── upload.py        # POST /upload
│   │   │   ├── chat.py          # POST /chat (streaming) + /chat/sync
│   │   │   └── health.py        # GET /health
│   │   ├── services/
│   │   │   ├── document_loader.py   # PDF/TXT text extraction
│   │   │   ├── chunking.py          # RecursiveCharacterTextSplitter wrapper
│   │   │   ├── embeddings.py        # Local sentence-transformers model
│   │   │   ├── llm.py               # Gemini prompt + streaming
│   │   │   └── rag_pipeline.py      # Orchestrates the full pipeline
│   │   ├── database/
│   │   │   └── vector_store.py      # ChromaDB wrapper
│   │   ├── models/
│   │   │   └── schemas.py           # Pydantic request/response models
│   │   ├── utils/
│   │   └── config.py                 # Centralized settings from .env
│   ├── tests/                        # pytest test suite
│   ├── uploads/                      # Temp storage during ingestion
│   ├── chroma_db/                    # Persistent vector DB (gitignored)
│   ├── main.py                       # FastAPI app entrypoint
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── pytest.ini
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── api/client.js             # Axios + SSE streaming client
│   │   ├── components/               # Header, UploadPanel, ChatPanel, ChatMessage, SourceCitations
│   │   ├── hooks/useDarkMode.js
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── vercel.json
│   └── .env.example
├── docker-compose.yml
├── render.yaml
└── README.md
```

## Tech Stack

| Layer            | Technology                                   |
|-------------------|-----------------------------------------------|
| Frontend          | React 18, Vite, Tailwind CSS, Axios, react-markdown |
| Backend           | FastAPI, Python 3.12                         |
| Orchestration     | LangChain (text splitting)                   |
| LLM               | Google Gemini 2.5 Flash (free tier)          |
| Embeddings        | sentence-transformers (`all-MiniLM-L6-v2`), local & free |
| Vector DB         | ChromaDB (persistent, local)                 |
| Document parsing  | PyPDF                                         |
| Deployment        | Vercel (frontend), Render (backend)          |
| Containerization  | Docker, docker-compose                        |
| Testing           | pytest, httpx                                 |

## Installation

### Prerequisites

- Python 3.12+
- Node.js 20+
- A free Gemini API key from [Google AI Studio](https://aistudio.google.com/app/apikey)

### Clone & install

```bash
git clone <your-repo-url>
cd document-ai-assistant

# Backend
cd backend
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # then edit .env and add your GEMINI_API_KEY

# Frontend
cd ../frontend
npm install
cp .env.example .env          # optional for local dev; defaults to the Vite proxy
```

## Environment Variables

### Backend (`backend/.env`)

| Variable | Description | Default |
|---|---|---|
| `GEMINI_API_KEY` | **Required.** Your Google AI Studio API key | — |
| `GEMINI_MODEL` | Gemini model name | `gemini-2.5-flash` |
| `EMBEDDING_MODEL_NAME` | Sentence-transformers model | `sentence-transformers/all-MiniLM-L6-v2` |
| `CHUNK_SIZE` | Characters per chunk | `500` |
| `CHUNK_OVERLAP` | Overlap between chunks | `100` |
| `TOP_K_RESULTS` | Chunks retrieved per question | `5` |
| `MAX_FILE_SIZE_MB` | Max upload size | `20` |
| `CHROMA_COLLECTION_NAME` | ChromaDB collection name | `documents` |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins | `*` |

### Frontend (`frontend/.env`)

| Variable | Description | Default |
|---|---|---|
| `VITE_API_URL` | Backend base URL | Vite dev proxy (`/api` → `localhost:8000`) |

## Running the Backend

```bash
cd backend
source venv/bin/activate
uvicorn main:app --reload --port 8000
```

- API base: `http://localhost:8000`
- Interactive docs (Swagger): `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

## Running the Frontend

```bash
cd frontend
npm run dev
```

- App: `http://localhost:5173`

Open the app, upload a PDF/TXT in the left panel, then ask questions in the chat panel on the right.

## Running with Docker

The fastest way to run the entire stack:

```bash
cp backend/.env.example backend/.env   # add your GEMINI_API_KEY
docker compose up --build
```

- Frontend: `http://localhost:3000`
- Backend: `http://localhost:8000`

## API Documentation

Full interactive documentation is auto-generated by FastAPI at `/docs` once the backend is running. Summary:

### `GET /health`
```json
{ "status": "ok", "gemini_configured": true, "documents_indexed": 83 }
```

### `POST /upload`
`multipart/form-data` with a `file` field (`.pdf` or `.txt`).

```json
{ "success": true, "filename": "handbook.pdf", "pages": 15, "chunks": 83, "message": "..." }
```

### `POST /chat`
Streams a Server-Sent-Events response. Request body:
```json
{ "question": "What is the refund policy?" }
```
Event stream:
```
data: {"type": "sources", "sources": [{"page": 3, "chunk_id": "p3_c1_14", "text": "...", "score": 0.82}]}
data: {"type": "token", "content": "The"}
data: {"type": "token", "content": " refund"}
data: {"type": "done"}
```

### `POST /chat/sync`
Same input, but returns the complete answer as plain JSON (no streaming) — useful for testing or non-browser clients.

```json
{ "answer": "...", "sources": [{ "page": 3, "chunk_id": "p3_c1_14", "text": "...", "source_file": "handbook.pdf", "score": 0.82 }] }
```

## The RAG Pipeline

1. **Load** — `DocumentLoader` extracts text from each page of a PDF (or the single "page" of a TXT file) using PyPDF.
2. **Chunk** — `ChunkingService` splits each page's text using LangChain's `RecursiveCharacterTextSplitter`, tagging every chunk with its page number and a unique ID.
3. **Embed** — `EmbeddingService` converts each chunk into a 384-dimensional vector using the local `all-MiniLM-L6-v2` model — no API calls, no cost.
4. **Store** — `VectorStore` persists the vectors, chunk text, and metadata in ChromaDB.
5. **Retrieve** — On a question, the query is embedded and ChromaDB returns the top-k most similar chunks (cosine similarity).
6. **Generate** — Those chunks are inserted into a strict "answer only from context" prompt sent to Gemini 2.5 Flash, which streams its response token-by-token back to the frontend.

## Chunking Strategy

- **Chunk size: 500 characters, overlap: 100 characters** — small enough for precise retrieval, with enough overlap that sentences split across a chunk boundary aren't lost entirely from either chunk.
- Chunking happens **per page**, not on the whole document at once — this is what allows every chunk to carry an accurate page number for citations.
- Uses a recursive splitter that prefers to break on paragraph → sentence → word boundaries (in that order), avoiding awkward mid-word cuts.

## Embedding Strategy

- Model: `all-MiniLM-L6-v2` — a compact (~80MB), fast sentence-transformer that produces strong semantic embeddings for retrieval tasks while running comfortably on CPU.
- Runs **entirely locally** — zero API cost, no rate limits, works offline once the model is downloaded/cached.
- The model is loaded once per process (`lru_cache`) since loading it is the most expensive part of a cold start.

## Vector Search

- ChromaDB is used with **cosine similarity** (`hnsw:space: cosine`) as the distance metric, which works well with sentence-transformer embeddings.
- The vector store is **persistent** — indexed data survives a server restart (stored under `backend/chroma_db/`).
- Each query returns the top-k chunks along with a similarity score (0–1) shown in the UI to indicate retrieval confidence.
- Uploading a new document clears the previous index, since this assistant is scoped to answering questions about the *current* document.

## Deployment

### Backend → Render

1. Push this repo to GitHub.
2. In Render, choose **New → Blueprint** and point it at the repo (uses `render.yaml` automatically), or manually create a Web Service with:
   - Root directory: `backend`
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
3. Add the `GEMINI_API_KEY` environment variable in the Render dashboard (never commit it).
4. Set `CORS_ORIGINS` to your deployed Vercel URL once you have it.

### Frontend → Vercel

1. Import the repo in Vercel, set the **root directory** to `frontend`.
2. Vercel auto-detects Vite (`vercel.json` is included for explicitness).
3. Add the environment variable `VITE_API_URL` = your Render backend URL (e.g. `https://document-ai-assistant-backend.onrender.com`).
4. Deploy.

> **Note on free tiers:** Render's free web services spin down after inactivity, so the first request after idling may take 30–60 seconds while the instance wakes up — this is expected, not a bug.

## Testing

```bash
cd backend
pytest
```

Covers health checks, upload validation (valid file, bad extension, empty file, oversized file), and chat guard rails (asking before uploading, empty questions). Live-generation tests are automatically skipped if `GEMINI_API_KEY` isn't set, so the suite still passes without secrets in CI.

## Screenshots

> _Add screenshots here after running the app locally:_
> - `docs/screenshot-upload.png` — Upload panel with drag & drop
> - `docs/screenshot-chat.png` — Chat conversation with streaming answer
> - `docs/screenshot-citations.png` — Expanded source citation
> - `docs/screenshot-dark-mode.png` — Dark mode view

## Future Improvements

- Multi-document support (index and query across several uploaded files at once)
- Persistent conversation history across sessions (currently in-memory per browser tab)
- User authentication and per-user document isolation
- Support for `.docx`, `.md`, and web URL ingestion
- Swap ChromaDB for a managed vector DB (e.g. Pinecone, Qdrant Cloud) for multi-instance deployments
- Add re-ranking (e.g. a cross-encoder) after initial retrieval for higher precision
- Add response caching for repeated questions
- OCR fallback for scanned/image-only PDFs

---

Built as a demonstration of a production-shaped RAG application: clean service boundaries, typed schemas, real-time streaming, verifiable citations, and free-tier-friendly deployment.
