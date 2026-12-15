"""
tests/test_rag_assistant.py
===========================
The assistant itself: retrieval candidate selection, the LLM plan contract, and
the degradation rules (no key / LLM failure / no candidates → keyword search).
"""
import sys
import os
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from unittest.mock import patch

import agent_client
import rag_assistant


@pytest.fixture(scope="module")
def flask_app():
    from app import app as _app
    _app.config["TESTING"] = True
    _app.config["RATELIMIT_ENABLED"] = False
    _app.config["WTF_CSRF_ENABLED"] = False
    yield _app


@pytest.fixture()
def tools(flask_app):
    """Three catalogue rows with distinctive vocabulary."""
    from models import Tool, db

    rows = [
        ("Notebridge OCR", "OCR", "Free", "https://ocr.example.com",
         "Extracts text from photos of handwritten notes"),
        ("Deckforge", "Productivity", "Paid", "https://deck.example.com",
         "Turns raw text into presentation slides"),
        ("Clipcutter", "Generative Video", "Freemium", "https://clip.example.com",
         "Cuts video clips and exports shorts"),
    ]
    with flask_app.app_context():
        for name, cat, pricing, url, desc in rows:
            if not Tool.query.filter_by(name=name).first():
                db.session.add(Tool(
                    name=name, category=cat, pricing=pricing, website=url,
                    short_description=desc, description=desc, logo="🔧",
                    tags=cat,
                ))
        db.session.commit()
    yield


CANDIDATES = [
    {"id": 1, "name": "Notebridge OCR", "category": "OCR", "pricing": "Free",
     "website": "https://ocr.example.com", "logo": "🔧",
     "short_description": "Extracts text from photos of handwritten notes", "tags": "OCR"},
    {"id": 2, "name": "Deckforge", "category": "Productivity", "pricing": "Paid",
     "website": "https://deck.example.com", "logo": "🔧",
     "short_description": "Turns raw text into presentation slides", "tags": "Productivity"},
]


class TestRetrieval:

    def test_lexical_retrieve_finds_matching_tool(self, flask_app, tools):
        with flask_app.app_context():
            names = [t["name"] for t in rag_assistant.retrieve("handwritten notes to slides", 5)]
        assert "Notebridge OCR" in names or "Deckforge" in names

    def test_retrieve_returns_empty_for_stopwords_only(self, flask_app, tools):
        with flask_app.app_context():
            assert rag_assistant.retrieve("the and of for", 5) == []

    def test_semantic_search_is_off_without_embeddings_key(self):
        import retrieval
        with patch.dict(os.environ, {"QWEN_BASE_URL": "", "QWEN_API_KEY": ""}, clear=False):
            assert retrieval.available() is False
            assert retrieval.search("handwritten notes") == []


class TestAnswerQuestion:

    def test_no_llm_config_falls_back_to_keyword_search(self, flask_app, tools):
        fallback = {"answer": "local answer", "tool_cards": [], "sources": ["local"]}
        with patch.dict(os.environ, {"QWEN_API_KEY": "", "QWEN_BASE_URL": ""}, clear=False), \
             patch.object(agent_client, "keyword_fallback", return_value=dict(fallback)):
            with flask_app.app_context():
                result = rag_assistant.answer_question("handwritten notes to ppt")
        assert result["fallback"] is True
        assert result["answer"] == "local answer"
        assert result["steps"] == []

    def test_llm_plan_maps_tools_to_cards(self, flask_app, tools):
        plan = {
            "summary": "OCR the notes, then build the deck.",
            "steps": ["1. Notebridge OCR the pages.", "2. Deckforge the text."],
            "tools": ["Notebridge OCR", "Deckforge"],
        }
        with patch.dict(os.environ, {"QWEN_API_KEY": "k", "QWEN_BASE_URL": "https://x/v1"}, clear=False), \
             patch.object(rag_assistant, "retrieve", return_value=CANDIDATES), \
             patch.object(rag_assistant, "_ask_llm", return_value=plan):
            with flask_app.app_context():
                result = rag_assistant.answer_question("handwritten notes to ppt")

        assert result["fallback"] is False
        assert result["steps"] == plan["steps"]
        assert [c["name"] for c in result["tool_cards"]] == ["Notebridge OCR", "Deckforge"]
        assert "OCR the notes" in result["answer"]
        assert "1. Notebridge OCR the pages." in result["answer"]

    def test_llm_failure_falls_back(self, flask_app, tools):
        fallback = {"answer": "local answer", "tool_cards": [], "sources": ["local"]}
        with patch.dict(os.environ, {"QWEN_API_KEY": "k", "QWEN_BASE_URL": "https://x/v1"}, clear=False), \
             patch.object(rag_assistant, "retrieve", return_value=CANDIDATES), \
             patch.object(rag_assistant, "_ask_llm", return_value=None), \
             patch.object(agent_client, "keyword_fallback", return_value=dict(fallback)):
            with flask_app.app_context():
                result = rag_assistant.answer_question("handwritten notes to ppt")
        assert result["fallback"] is True

    def test_unknown_tool_names_still_return_cards(self, flask_app, tools):
        plan = {"summary": "Try these.", "steps": [], "tools": ["Nonexistent Tool"]}
        with patch.dict(os.environ, {"QWEN_API_KEY": "k", "QWEN_BASE_URL": "https://x/v1"}, clear=False), \
             patch.object(rag_assistant, "retrieve", return_value=CANDIDATES), \
             patch.object(rag_assistant, "_ask_llm", return_value=plan):
            with flask_app.app_context():
                result = rag_assistant.answer_question("anything")
        # never invent a card the catalogue doesn't have
        assert all(c["name"] in {c["name"] for c in CANDIDATES} for c in result["tool_cards"])


class TestJsonParsing:

    def test_plain_json(self):
        assert rag_assistant._parse_json_reply('{"a": 1}') == {"a": 1}

    def test_fenced_json(self):
        assert rag_assistant._parse_json_reply('```json\n{"a": 1}\n```') == {"a": 1}

    def test_json_with_prose_around_it(self):
        assert rag_assistant._parse_json_reply('Sure!\n{"a": 1}\nhope that helps') == {"a": 1}

    def test_garbage_returns_none(self):
        assert rag_assistant._parse_json_reply("no json here") is None

class TestVectorRetrieval:
    """sqlite-vec wiring, proven with an injected embedder (no network in tests)."""

    def _embed(self, texts, transform=None):
        # 64-dim bag of hashed words: deterministic, good enough to prove plumbing
        import hashlib
        out = []
        for t in texts:
            v = [0.0] * 64
            for w in t.lower().split():
                v[int(hashlib.md5(w.encode()).hexdigest(), 16) % 64] += 1.0
            out.append(v)
        return out

    def test_build_and_search_roundtrip(self, flask_app, tools, tmp_path):
        import retrieval
        from unittest.mock import patch

        db_path = str(tmp_path / "vec.db")
        env = {"QWEN_BASE_URL": "https://x/v1", "QWEN_API_KEY": "k",
               "QWEN_EMBED_DIM": "64", "TOOL_VECTORS_PATH": db_path}
        retrieval._READY.clear()
        try:
            with patch.dict(os.environ, env, clear=False), \
                 patch.object(retrieval, "_embed", side_effect=self._embed):
                with flask_app.app_context():
                    assert retrieval.build() is True
                    assert retrieval.ready() is True
                    hits = retrieval.search("handwritten notes", 3)
            assert hits, "expected at least one hit from the vector index"
            assert all("name" in h for h in hits)
        finally:
            retrieval._READY.clear()

    def test_search_is_empty_when_unavailable(self):
        import retrieval
        from unittest.mock import patch

        retrieval._READY.clear()
        with patch.dict(os.environ, {"QWEN_BASE_URL": "", "QWEN_API_KEY": ""}, clear=False):
            assert retrieval.search("anything") == []
