"""Tests for the web layer.

These stub out the LLM-backed agent with a fake that yields canned tokens, so
the streaming HTTP plumbing is exercised end-to-end without an API key.
"""

from fastapi.testclient import TestClient

from src import web


class FakeAgent:
    """Stand-in for ResearchAgent that streams fixed tokens."""

    def __init__(self):
        self.seen = []

    def stream(self, message):
        self.seen.append(message)
        for token in ["Tokyo ", "is ", "~6.7x ", "larger."]:
            yield token


def test_chat_streams_tokens(monkeypatch):
    fake = FakeAgent()
    monkeypatch.setattr(web, "_get_agent", lambda session_id: fake)
    client = TestClient(web.app)

    resp = client.post("/api/chat", json={"message": "Compare Tokyo and Paris", "session_id": "s1"})

    assert resp.status_code == 200
    assert resp.text == "Tokyo is ~6.7x larger."
    assert fake.seen == ["Compare Tokyo and Paris"]


def test_chat_rejects_empty_message():
    client = TestClient(web.app)
    resp = client.post("/api/chat", json={"message": "   ", "session_id": "s1"})
    assert resp.status_code == 200
    assert "Please enter a message" in resp.text


def test_sessions_are_isolated(monkeypatch):
    """Each session id gets its own agent instance (no real client built)."""
    monkeypatch.setattr(web, "ResearchAgent", FakeAgent)
    web._agents.clear()
    a1 = web._get_agent("alice")
    a2 = web._get_agent("bob")
    a1_again = web._get_agent("alice")
    assert a1 is a1_again
    assert a1 is not a2


def test_index_served():
    client = TestClient(web.app)
    resp = client.get("/")
    assert resp.status_code == 200
    assert "Agentic Research Assistant" in resp.text
