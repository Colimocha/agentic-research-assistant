"""A small FastAPI web interface for the research agent.

Serves a single-page chat UI and streams the agent's answer back token-by-token
over a plain-text HTTP stream. Each browser session gets its own agent (and so
its own conversation history), keyed by a client-generated session id.

Run with:  uvicorn src.web:app --reload
Then open: http://127.0.0.1:8000
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, StreamingResponse

from .agent import ResearchAgent

app = FastAPI(title="Agentic Research Assistant")

STATIC_DIR = Path(__file__).resolve().parent / "static"

# In-memory session store. Fine for a single-process demo; a production app
# would use a shared store (Redis, a DB) and evict idle sessions.
_agents: dict[str, ResearchAgent] = {}


def _get_agent(session_id: str) -> ResearchAgent:
    if session_id not in _agents:
        _agents[session_id] = ResearchAgent()
    return _agents[session_id]


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.post("/api/chat")
async def chat(request: Request) -> StreamingResponse:
    body = await request.json()
    message = (body.get("message") or "").strip()
    session_id = body.get("session_id") or "default"

    if not message:
        return StreamingResponse(iter(["Please enter a message."]), media_type="text/plain")

    agent = _get_agent(session_id)

    # A sync generator; Starlette drives it in a threadpool so the blocking
    # SDK calls don't stall the event loop.
    def token_stream():
        try:
            yield from agent.stream(message)
        except Exception as exc:  # noqa: BLE001 - stream a readable error to the UI
            yield f"\n\n[error: {exc}]"

    return StreamingResponse(token_stream(), media_type="text/plain")
