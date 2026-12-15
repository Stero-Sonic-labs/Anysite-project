"""
tests/test_agent_route.py
=========================
Pytest integration tests for the /api/agent/chat Flask route.
Uses app.test_client() with agent_client calls fully mocked.

Run with:
    pytest tests/test_agent_route.py -v
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from unittest.mock import patch, MagicMock

import agent_client as _agent_module
from agent_client import N8NUnavailableError, N8NResponseParseError


# ─────────────────────────────────────────────────────────────────────────────
# App fixture
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def flask_app():
    """Create a Flask test app instance once per module."""
    from app import app as _app
    _app.config["TESTING"] = True
    _app.config["RATELIMIT_ENABLED"] = False  # disable rate limiting in tests
    _app.config["WTF_CSRF_ENABLED"] = False
    yield _app


@pytest.fixture()
def client(flask_app):
    """Thread-safe test client for each test."""
    with flask_app.test_client() as c:
        yield c


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _post_chat(client, payload):
    return client.post(
        "/api/agent/chat",
        json=payload,
        content_type="application/json",
    )


_MOCK_N8N_RESULT = {
    "answer": "Here are some great coding tools.",
    "tool_cards": [
        {
            "name": "GitHub Copilot",
            "pricing": "Paid",
            "website": "https://github.com/features/copilot",
            "description": "AI pair programmer.",
            "logo": "💻",
        }
    ],
    "sources": ["AnySite Hub tool database", "n8n RAG workflow"],
}


# ─────────────────────────────────────────────────────────────────────────────
# Test cases
# ─────────────────────────────────────────────────────────────────────────────

class TestAgentChatRoute:

    def test_missing_message_returns_400(self, client):
        """Empty JSON body → 400 with helpful error."""
        resp = _post_chat(client, {})
        assert resp.status_code == 400
        data = resp.get_json()
        assert data["success"] is False
        assert "message" in data

    def test_empty_message_string_returns_400(self, client):
        resp = _post_chat(client, {"message": "   "})
        assert resp.status_code == 400

    def test_successful_n8n_response(self, client):
        """Happy path: n8n returns structured data → 200 with correct shape."""
        with patch.object(_agent_module, "call_n8n", return_value=_MOCK_N8N_RESULT):
            resp = _post_chat(client, {"message": "best coding tools", "session_id": "s1"})

        assert resp.status_code == 200
        data = resp.get_json()
        assert data["success"] is True
        assert data["fallback"] is False
        assert data["answer"] == _MOCK_N8N_RESULT["answer"]
        assert isinstance(data["tool_cards"], list)
        assert data["tool_cards"][0]["name"] == "GitHub Copilot"
        assert isinstance(data["sources"], list)
        assert data["session_id"] == "s1"

    def test_n8n_unavailable_triggers_fallback(self, client):
        """When N8NUnavailableError is raised, route falls back and sets fallback=True."""
        fallback_result = {
            "answer": "Try the search bar (AI is temporarily unavailable).",
            "tool_cards": [],
            "sources": ["AnySite Hub tool database (local keyword search)"],
        }
        with patch.object(_agent_module, "call_n8n", side_effect=N8NUnavailableError("down")), \
             patch.object(_agent_module, "keyword_fallback", return_value=fallback_result):
            resp = _post_chat(client, {"message": "video tools", "session_id": "s2"})

        assert resp.status_code == 200
        data = resp.get_json()
        assert data["success"] is True
        assert data["fallback"] is True
        assert "temporarily unavailable" in data["answer"]

    def test_n8n_parse_error_triggers_fallback(self, client):
        """Malformed n8n response → fallback path, not 503."""
        fallback_result = {
            "answer": "Keyword results served.",
            "tool_cards": [{"name": "Otter.ai", "pricing": "Freemium",
                            "website": "https://otter.ai", "description": "Transcription.", "logo": "🎙️"}],
            "sources": ["local DB"],
        }
        with patch.object(_agent_module, "call_n8n", side_effect=N8NResponseParseError("bad JSON")), \
             patch.object(_agent_module, "keyword_fallback", return_value=fallback_result):
            resp = _post_chat(client, {"message": "transcription tools"})

        assert resp.status_code == 200
        data = resp.get_json()
        assert data["fallback"] is True
        assert data["tool_cards"][0]["name"] == "Otter.ai"

    def test_unexpected_exception_returns_503(self, client):
        """An unhandled exception in agent_client → 503 JSON (not 500)."""
        with patch.object(_agent_module, "call_n8n", side_effect=RuntimeError("kaboom")):
            resp = _post_chat(client, {"message": "something"})

        assert resp.status_code == 503
        data = resp.get_json()
        assert data["success"] is False

    def test_session_id_echoed_in_response(self, client):
        """session_id from request is echoed back in response."""
        with patch.object(_agent_module, "call_n8n", return_value=_MOCK_N8N_RESULT):
            resp = _post_chat(client, {"message": "AI tools", "session_id": "my-unique-session"})

        data = resp.get_json()
        assert data["session_id"] == "my-unique-session"

    def test_default_session_id_when_omitted(self, client):
        """When session_id is not provided it defaults to 'anon'."""
        with patch.object(_agent_module, "call_n8n", return_value=_MOCK_N8N_RESULT):
            resp = _post_chat(client, {"message": "writing tools"})

        data = resp.get_json()
        assert data["session_id"] == "anon"

    def test_chat_history_accepted_without_error(self, client):
        """chat_history list is accepted and forwarded to call_n8n."""
        history = [
            {"role": "user", "content": "What is Jasper?"},
            {"role": "assistant", "content": "It is an AI writing tool."},
        ]
        with patch.object(_agent_module, "call_n8n", return_value=_MOCK_N8N_RESULT) as mock_call:
            resp = _post_chat(client, {
                "message": "Tell me more about Jasper.",
                "session_id": "s3",
                "chat_history": history,
            })

        assert resp.status_code == 200
        # Verify call_n8n was called with the provided history
        mock_call.assert_called_once_with(
            "Tell me more about Jasper.", "s3", history
        )

# -----------------------------------------------------------------------------
# The floating chat widget uses /api/chat, not /api/agent/chat
# -----------------------------------------------------------------------------

class TestChatWidgetRoute:

    def test_widget_falls_back_when_n8n_dead(self, client):
        """Dead webhook must still answer from the local DB, not show an error."""
        fallback_result = {"answer": "Local results.", "tool_cards": [], "sources": []}
        with patch.object(_agent_module, "call_n8n", side_effect=N8NUnavailableError("down")), \
             patch.object(_agent_module, "keyword_fallback", return_value=fallback_result):
            resp = client.post("/api/chat", json={"message": "video tools", "sessionId": "w1"})

        assert resp.status_code == 200
        data = resp.get_json()
        assert data["success"] is True
        assert data["fallback"] is True
        assert data["message"] == "Local results."
        assert data["sessionId"] == "w1"

    def test_widget_rejects_empty_message(self, client):
        resp = client.post("/api/chat", json={"message": "   "})
        assert resp.status_code == 400
