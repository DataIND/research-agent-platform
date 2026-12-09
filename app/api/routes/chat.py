import asyncio
import json
import logging
from collections.abc import Iterator

import httpx
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from ollama import ResponseError

from app.schemas.chat import ChatRequest, ChatResponse
from app.agents.research_agent import get_agent_response, stream_agent_response


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1",
    tags=["Chat"]
)

OLLAMA_UNREACHABLE = (
    "Could not reach the Ollama server. Check that Ollama is running."
)
AGENT_FAILED = "The research agent failed. Check the API server logs for details."


def _error_for(exc: Exception) -> tuple[int, str]:
    """Map an agent exception to an HTTP status and a message safe to show."""
    # The Ollama client raises the built-in ConnectionError when it cannot
    # reach the server.
    if isinstance(exc, (ConnectionError, httpx.ConnectError)):
        return 503, OLLAMA_UNREACHABLE
    if isinstance(exc, ResponseError):
        # Messages from Ollama itself, such as "model 'x' not found".
        return 502, f"Ollama returned an error: {exc.error}"
    return 500, AGENT_FAILED


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):

    try:
        result = await asyncio.to_thread(
            get_agent_response,
            request.query
        )
    except Exception as exc:
        logger.exception("Agent execution failed")
        status_code, detail = _error_for(exc)
        raise HTTPException(status_code=status_code, detail=detail) from exc

    return ChatResponse(
        query=request.query,
        answer=result["answer"],
        sources=result["sources"],
        status="success"
    )


def _ndjson_events(query: str) -> Iterator[str]:
    try:
        for event in stream_agent_response(query):
            yield json.dumps(event, ensure_ascii=False) + "\n"
    except Exception as exc:
        logger.exception("Agent execution failed")
        _status_code, message = _error_for(exc)
        yield json.dumps({"type": "error", "message": message}) + "\n"


@router.post(
    "/chat/stream",
    response_class=StreamingResponse,
    responses={200: {"content": {"application/x-ndjson": {}}}},
)
async def chat_stream(request: ChatRequest):
    """Stream the agent's progress as newline-delimited JSON events.

    Each line is one event: "search", "token", "final" or "error".
    """
    # StreamingResponse iterates a sync generator in a worker thread, so model
    # and search calls do not block the event loop.
    return StreamingResponse(
        _ndjson_events(request.query),
        media_type="application/x-ndjson",
    )
