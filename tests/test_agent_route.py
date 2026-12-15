"""
tests/test_agent_route.py
=========================
Route-level tests for the two chat endpoints. They prove the routes map the
assistant's result onto JSON and handle bad input; the assistant logic itself is
covered by test_rag_assistant.py.

The contract changed with the RAG rewrite: the routes no longer talk to n8n, they
call rag_assistant.answer_question (which itself falls back to keyword search).
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from unittest.mock import patch

import rag_assistant


@pytest.fixture(scope="module")
def flask_app():
    from app import app as _app
    _app.config["TESTING"] = True
    _app.config["RATELIMIT_ENABLED"] = False
    _app.config["WTF_CSRF_ENABLED"] = False
    yield _app


@pytest.fixture()
def client(flask_app):
    with flask_app.test_client() as c:
        yield c


RESULT = {
    "answer": "OCR the notes, then build the slides.",
    "steps": [
        "1. Scan the notes through an OCR tool.",
        "2. Paste the text into AiPPT.",
        "3. Polish the deck in Canva.",
    ],
    "tool_cards": [
        {
            "name": "AiPPT",
            "pricing": "Paid",
            "website": "https://aippt.com",
            "description": "Presentation generator.",
            "logo": "\U0001F4CA",
        }
    ],
    "sources": ["AnySite Hub tool database", "Qwen"],
    "fallback": False,
}


class TestAgentChatRoute:

    def test_missing_message_returns_400(self, client):
        resp = client.post("/api/agent/chat", json={})
        assert resp.status_code == 400
        assert resp.get_json()["success"] is False

    def test_empty_message_string_returns_400(self, client):
        assert client.post("/api/agent/chat", json={"message": "   "}).status_code == 400

    def test_successful_answer_shape(self, client):
        with patch.object(rag_assistant, "answer_question", return_value=RESULT):
            resp = client.post(
                "/api/agent/chat",
                json={"message": "handwritten notes to ppt", "session_id": "s1"},
            )

        assert resp.status_code == 200
        data = resp.get_json()
        assert data["success"] is True
        assert data["fallback"] is False
        assert data["answer"] == RESULT["answer"]
        assert data["steps"] == RESULT["steps"]
        assert data["tool_cards"][0]["name"] == "AiPPT"
        assert data["session_id"] == "s1"

    def test_session_id_defaults_to_anon(self, client):
        with patch.object(rag_assistant, "answer_question", return_value=RESULT):
            data = client.post("/api/agent/chat", json={"message": "writing tools"}).get_json()
        assert data["session_id"] == "anon"

    def test_assistant_failure_returns_503(self, client):
        with patch.object(rag_assistant, "answer_question", side_effect=RuntimeError("kaboom")):
            resp = client.post("/api/agent/chat", json={"message": "something"})
        assert resp.status_code == 503
        assert resp.get_json()["success"] is False


class TestChatWidgetRoute:
    """The floating widget posts to /api/chat and renders .message"""

    def test_widget_rejects_empty_message(self, client):
        assert client.post("/api/chat", json={"message": "   "}).status_code == 400

    def test_widget_gets_answer_steps_and_session(self, client):
        with patch.object(rag_assistant, "answer_question", return_value=RESULT):
            resp = client.post("/api/chat", json={"message": "notes to ppt", "sessionId": "w1"})

        assert resp.status_code == 200
        data = resp.get_json()
        assert data["success"] is True
        assert data["message"] == RESULT["answer"]
        assert data["steps"] == RESULT["steps"]
        assert data["sessionId"] == "w1"
        assert data["fallback"] is False
