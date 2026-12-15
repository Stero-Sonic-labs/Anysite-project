"""
tests/test_agent_client.py
==========================
Pytest unit tests for agent_client module.
All network calls are mocked — no real n8n or database required.

Run with:
    pytest tests/test_agent_client.py -v
"""
import sys
import os

# Ensure the project root is on sys.path so agent_client is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
import requests
from unittest.mock import MagicMock, patch

import agent_client
from agent_client import (
    N8NUnavailableError,
    N8NResponseParseError,
    parse_n8n_response,
    build_chat_history_prompt,
    call_n8n,
)


# ─────────────────────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch):
    """Speed up retry back-off by zeroing out any sleep calls."""
    monkeypatch.setattr("time.sleep", lambda _: None)


# ─────────────────────────────────────────────────────────────────────────────
# parse_n8n_response unit tests
# ─────────────────────────────────────────────────────────────────────────────

class TestParseN8nResponse:
    def test_list_with_output_key(self):
        raw = [{"output": "Here are some tools…"}]
        result = parse_n8n_response(raw)
        assert result["answer"] == "Here are some tools…"
        assert isinstance(result["tool_cards"], list)
        assert isinstance(result["sources"], list)

    def test_dict_with_text_key(self):
        raw = {"text": "Use ChatGPT for writing."}
        result = parse_n8n_response(raw)
        assert "ChatGPT" in result["answer"]

    def test_plain_string(self):
        result = parse_n8n_response("Just a plain string response.")
        assert result["answer"] == "Just a plain string response."

    def test_pre_built_tool_cards_are_preserved(self):
        raw = {
            "output": "Here are two tools.",
            "tool_cards": [
                {"name": "Runway ML", "pricing": "Freemium", "website": "https://runwayml.com",
                 "description": "Video AI.", "logo": "🎬"},
            ],
            "sources": ["Custom source"],
        }
        result = parse_n8n_response(raw)
        assert len(result["tool_cards"]) == 1
        assert result["tool_cards"][0]["name"] == "Runway ML"
        assert result["sources"] == ["Custom source"]

    def test_empty_list_returns_empty_answer(self):
        result = parse_n8n_response([])
        assert result["answer"] == ""

    def test_invalid_type_raises_parse_error(self):
        with pytest.raises(N8NResponseParseError):
            parse_n8n_response(12345)

    def test_text_card_extraction_from_markdown(self):
        raw = "**Midjourney** — Paid | https://midjourney.com\nAI image generator."
        result = parse_n8n_response(raw)
        # Should have extracted at least one card from the markdown pattern
        assert len(result["tool_cards"]) >= 1
        assert result["tool_cards"][0]["name"] == "Midjourney"


# ─────────────────────────────────────────────────────────────────────────────
# build_chat_history_prompt unit tests
# ─────────────────────────────────────────────────────────────────────────────

class TestBuildChatHistoryPrompt:
    def test_no_history_returns_message(self):
        assert build_chat_history_prompt("hello", None) == "hello"

    def test_history_appended_correctly(self):
        history = [
            {"role": "user", "content": "What is Midjourney?"},
            {"role": "assistant", "content": "It is an AI image tool."},
        ]
        result = build_chat_history_prompt("Tell me more.", history)
        assert "What is Midjourney?" in result
        assert "Tell me more." in result
        assert result.endswith("User: Tell me more.")

    def test_history_capped_at_10_turns(self):
        history = [{"role": "user", "content": f"msg {i}"} for i in range(20)]
        result = build_chat_history_prompt("last", history)
        # Should only include last 10 of the 20 history items + final message
        lines = [l for l in result.splitlines() if l.strip()]
        assert len(lines) <= 12  # 10 history + 1 final


# ─────────────────────────────────────────────────────────────────────────────
# call_n8n integration tests (mocked requests)
# ─────────────────────────────────────────────────────────────────────────────

class TestCallN8n:
    def _mock_response(self, json_data=None, text=None, status=200):
        """Build a mock requests.Response object."""
        mock_resp = MagicMock()
        mock_resp.status_code = status
        mock_resp.raise_for_status = MagicMock(
            side_effect=requests.HTTPError() if status >= 400 else None
        )
        if json_data is not None:
            mock_resp.json.return_value = json_data
        elif text is not None:
            mock_resp.json.side_effect = ValueError("no JSON")
            mock_resp.text = text
        return mock_resp

    def test_success_with_output_key(self):
        mock_resp = self._mock_response(json_data=[{"output": "Here are coding tools."}])
        with patch("requests.post", return_value=mock_resp) as mock_post:
            result = call_n8n("coding tools", "sess-1")
        mock_post.assert_called_once()
        assert result["answer"] == "Here are coding tools."
        assert "fallback" not in result  # parser only returns answer/tool_cards/sources; route adds the flag
        # parse result type check
        assert isinstance(result["tool_cards"], list)

    def test_success_with_structured_tool_cards(self):
        payload = {
            "output": "Great tools found.",
            "tool_cards": [
                {"name": "GitHub Copilot", "pricing": "Paid",
                 "website": "https://copilot.github.com",
                 "description": "AI pair programmer.", "logo": "💻"}
            ],
            "sources": ["GitHub", "OpenAI"],
        }
        mock_resp = self._mock_response(json_data=payload)
        with patch("requests.post", return_value=mock_resp):
            result = call_n8n("coding assistant", "sess-2")
        assert result["tool_cards"][0]["name"] == "GitHub Copilot"
        assert result["sources"] == ["GitHub", "OpenAI"]

    def test_plain_text_response(self):
        mock_resp = self._mock_response(text="Try using ChatGPT for writing.")
        with patch("requests.post", return_value=mock_resp):
            result = call_n8n("writing tool", "sess-3")
        assert "ChatGPT" in result["answer"]

    def test_timeout_exhausts_retries_raises_N8NUnavailableError(self):
        """All retry attempts time out → N8NUnavailableError must be raised."""
        with patch("requests.post", side_effect=requests.Timeout("timed out")):
            with pytest.raises(N8NUnavailableError):
                call_n8n("writing tool", "sess-4")

    def test_connection_error_exhausts_retries_raises_N8NUnavailableError(self):
        with patch("requests.post", side_effect=requests.ConnectionError("refused")):
            with pytest.raises(N8NUnavailableError):
                call_n8n("any query", "sess-5")

    def test_http_500_raises_N8NUnavailableError(self):
        """A broken/deleted workflow (4xx/5xx) counts as unavailable so routes fall back."""
        mock_resp = self._mock_response(status=500)
        mock_resp.raise_for_status.side_effect = requests.HTTPError("500 Server Error")
        with patch("requests.post", return_value=mock_resp):
            with pytest.raises(N8NUnavailableError):
                call_n8n("query", "sess-6")

    def test_session_id_sent_in_payload(self):
        mock_resp = self._mock_response(json_data=[{"output": "OK"}])
        with patch("requests.post", return_value=mock_resp) as mock_post:
            call_n8n("hello", "my-session-99")
        _, kwargs = mock_post.call_args
        sent_json = kwargs.get("json", {})
        assert "my-session-99" in str(sent_json)

    def test_chat_history_included_in_prompt(self):
        history = [{"role": "user", "content": "What is MidJourney?"},
                   {"role": "assistant", "content": "It's an image AI."}]
        mock_resp = self._mock_response(json_data=[{"output": "More info."}])
        with patch("requests.post", return_value=mock_resp) as mock_post:
            call_n8n("Tell me more.", "sess-7", chat_history=history)
        _, kwargs = mock_post.call_args
        sent_payload = str(kwargs.get("json", ""))
        assert "MidJourney" in sent_payload or "What is MidJourney" in sent_payload
