"""
POST /chat — ask a question about the currently indexed document.

Streams the answer to the client using Server-Sent Events (SSE) so the
frontend can render tokens as they arrive, ChatGPT-style. A non-streaming
/chat/sync endpoint is also provided as a simple JSON fallback (useful for
tests, curl, or clients that don't support streaming).
"""

import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.models.schemas import ChatRequest, ChatResponse, SourceChunk
from app.services.llm import LLMConfigError
from app.services.rag_pipeline import rag_pipeline

router = APIRouter()


def _format_sse(data: dict) -> str:
    """Format a dict as a single Server-Sent-Events `data:` frame."""
    return f"data: {json.dumps(data)}\n\n"


@router.post("/chat")
async def chat_stream(request: ChatRequest):
    """Stream a grounded answer to the user's question as Server-Sent Events.

    Event types sent to the client (each a JSON object on a `data:` line):
      - {"type": "sources", "sources": [...]}  -- sent once, immediately
      - {"type": "token", "content": "..."}    -- sent repeatedly as text streams in
      - {"type": "done"}                       -- sent once, at the end
      - {"type": "error", "message": "..."}    -- sent if something fails
    """
    if rag_pipeline.document_count() == 0:
        raise HTTPException(
            status_code=400,
            detail="No document has been uploaded yet. Upload a document first.",
        )

    def event_generator():
        try:
            for event in rag_pipeline.stream_answer(request.question):
                yield _format_sse(event)
        except LLMConfigError as exc:
            yield _format_sse({"type": "error", "message": str(exc)})
        except Exception as exc:  # noqa: BLE001
            yield _format_sse({"type": "error", "message": f"Unexpected error: {exc}"})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # disable buffering on nginx-style proxies
        },
    )


@router.post("/chat/sync", response_model=ChatResponse)
async def chat_sync(request: ChatRequest) -> ChatResponse:
    """Non-streaming JSON version of /chat. Returns the complete answer at once."""
    if rag_pipeline.document_count() == 0:
        raise HTTPException(
            status_code=400,
            detail="No document has been uploaded yet. Upload a document first.",
        )

    try:
        result = rag_pipeline.answer_sync(request.question)
    except LLMConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Failed to generate answer: {exc}") from exc

    sources = [
        SourceChunk(
            page=s["page_number"],
            chunk_id=s["chunk_id"],
            text=s["text"],
            source_file=s["source_file"],
            score=s.get("score"),
        )
        for s in result["sources"]
    ]
    return ChatResponse(answer=result["answer"], sources=sources)
