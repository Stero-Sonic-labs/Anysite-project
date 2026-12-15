"""
agent_client.py — n8n RAG Agent Client for AnySite Hub
=======================================================
Handles all communication with the n8n webhook-based RAG agent:
  - Calls the n8n webhook with retry/timeout logic (tenacity)
  - Parses structured tool cards and source citations from the response
  - Falls back to local SQLAlchemy keyword search when n8n is unavailable
  - Formats chat history for multi-turn conversations

Environment variables (read from .env via python-dotenv):
  N8N_WEBHOOK_URL       — full URL to the n8n webhook endpoint
  N8N_TIMEOUT_SECONDS   — per-attempt timeout in seconds (default: 25)
  N8N_MAX_RETRIES       — number of retry attempts (default: 3)
"""

from __future__ import annotations

import logging
import os
import re
from typing import Any

import requests

# Tenacity for retry logic — graceful fallback if not installed
try:
    from tenacity import (
        retry,
        retry_if_exception_type,
        stop_after_attempt,
        wait_exponential,
    )
    _TENACITY_AVAILABLE = True
except ImportError:  # pragma: no cover
    _TENACITY_AVAILABLE = False

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Configuration (resolved at import time from env; can be overridden in tests)
# ---------------------------------------------------------------------------
N8N_WEBHOOK_URL: str = os.environ.get(
    "N8N_WEBHOOK_URL",
    "https://projecttest5698.app.n8n.cloud/webhook/762bc376-033d-4af0-8f68-e690e811bf31",
)
N8N_TIMEOUT: int = int(os.environ.get("N8N_TIMEOUT_SECONDS", "25"))
N8N_MAX_RETRIES: int = int(os.environ.get("N8N_MAX_RETRIES", "3"))

# Pricing badge colours used in the formatted tool card markdown
_PRICING_BADGE: dict[str, str] = {
    "free": "🟢",
    "freemium": "🔵",
    "paid": "🔴",
    "open source": "🟣",
    "open_source": "🟣",
    "unknown": "⚪",
}

# ---------------------------------------------------------------------------
# Custom exceptions
# ---------------------------------------------------------------------------


class N8NUnavailableError(RuntimeError):
    """Raised when all n8n retry attempts are exhausted."""


class N8NResponseParseError(ValueError):
    """Raised when the n8n response cannot be parsed into expected structure."""


# ---------------------------------------------------------------------------
# Response parsing helpers
# ---------------------------------------------------------------------------


def _extract_tool_cards_from_text(text: str) -> list[dict[str, str]]:
    """
    Best-effort extraction of tool cards from plain-text LLM output.

    Looks for patterns like:
        **Tool Name** — Free | https://tool.com
        Description snippet.

    Returns a list of dicts compatible with the tool_cards contract.
    """
    cards: list[dict[str, str]] = []
    # Match: **Name** lines optionally followed by pricing and URL on same line
    pattern = re.compile(
        r"\*\*(.+?)\*\*.*?(?:—|-)\s*([^\n|]+?)?\s*\|\s*(https?://\S+)?",
        re.IGNORECASE,
    )
    for match in pattern.finditer(text):
        name = match.group(1).strip()
        pricing = (match.group(2) or "Unknown").strip()
        website = (match.group(3) or "").strip()
        cards.append(
            {
                "name": name,
                "pricing": pricing,
                "website": website,
                "description": "",
                "logo": "🔧",
            }
        )
    return cards


def parse_n8n_response(raw: Any) -> dict[str, Any]:
    """
    Parse and normalise the n8n webhook response into the standard contract:

    Input may be:
      - A list of dicts from n8n (e.g. [{"output": "..."}])
      - A dict with an "output" or "text" key
      - A plain string

    Returns:
    {
        "answer": str,
        "tool_cards": list[dict],
        "sources": list[str],
    }
    """
    # ── Unwrap list ──────────────────────────────────────────────────────────
    if isinstance(raw, list):
        # n8n often returns [{"output": "..."}] or [{"text": "..."}]
        raw = raw[0] if raw else {}

    # ── Extract answer text ──────────────────────────────────────────────────
    if isinstance(raw, dict):
        answer: str = (
            raw.get("output")
            or raw.get("text")
            or raw.get("answer")
            or raw.get("message")
            or raw.get("response")
            or ""
        )
        # Honour pre-built tool_cards if n8n already structured them
        tool_cards: list[dict] = raw.get("tool_cards", [])
        sources: list[str] = raw.get("sources", [])
    elif isinstance(raw, str):
        answer = raw
        tool_cards = []
        sources = []
    else:
        raise N8NResponseParseError(f"Unexpected n8n response type: {type(raw)}")

    # ── If n8n didn't return structured cards, try to extract from text ──────
    if not tool_cards and answer:
        tool_cards = _extract_tool_cards_from_text(answer)

    # ── Default sources ──────────────────────────────────────────────────────
    if not sources:
        sources = ["AnySite Hub tool database", "n8n RAG workflow"]

    return {"answer": answer, "tool_cards": tool_cards, "sources": sources}


# ---------------------------------------------------------------------------
# Chat history formatting
# ---------------------------------------------------------------------------


def build_chat_history_prompt(
    message: str,
    chat_history: list[dict[str, str]] | None,
) -> str:
    """
    Combine prior turns with the new message into a single prompt string.

    Each item in chat_history should be {"role": "user"|"assistant", "content": "..."}.
    The final user message is appended.
    """
    if not chat_history:
        return message

    turns: list[str] = []
    for turn in chat_history[-10:]:  # cap history at last 10 turns
        role = turn.get("role", "user").capitalize()
        content = turn.get("content", "").strip()
        if content:
            turns.append(f"{role}: {content}")

    turns.append(f"User: {message}")
    return "\n".join(turns)


# ---------------------------------------------------------------------------
# Keyword fallback (direct DB search — no n8n required)
# ---------------------------------------------------------------------------


def keyword_fallback(message: str) -> dict[str, Any]:
    """
    Search the local Tool table for keywords from the user's message.

    Requires an active Flask application context.
    Falls back gracefully to an empty result set if DB is unavailable.

    Returns the standard response contract with fallback=True implied by caller.
    """
    from models import Tool  # local import to avoid circular dep at module level

    try:
        # Extract meaningful words (≥3 chars) from the message
        words = [w for w in re.findall(r"\b\w{3,}\b", message.lower()) if w not in _STOP_WORDS]
        if not words:
            words = [message[:50]]

        # Build ILIKE OR conditions across name and short_description
        from sqlalchemy import or_

        conditions = []
        for word in words[:5]:  # cap to top 5 keywords
            pattern = f"%{word}%"
            conditions.append(Tool.name.ilike(pattern))
            conditions.append(Tool.short_description.ilike(pattern))
            conditions.append(Tool.description.ilike(pattern))

        tools = Tool.query.filter(or_(*conditions)).limit(8).all()

        tool_cards = [
            {
                "name": t.name,
                "pricing": t.pricing or "Unknown",
                "website": t.website or "",
                "description": (t.short_description or t.description or "")[:150],
                "logo": t.logo or "🔧",
            }
            for t in tools
        ]

        if tools:
            names = ", ".join(t.name for t in tools[:3])
            answer = (
                f"Here are some tools matching your search for **'{message}'**: "
                f"{names}"
                + (" and more." if len(tools) > 3 else ".")
                + "\n\n*(Results from local database — AI assistant is temporarily unavailable.)*"
            )
        else:
            answer = (
                "I couldn't find specific tools matching your query right now. "
                "The AI assistant is temporarily unavailable. "
                "Try browsing by **category** or using the **search bar**."
            )

        return {
            "answer": answer,
            "tool_cards": tool_cards,
            "sources": ["AnySite Hub tool database (local keyword search)"],
        }

    except Exception as exc:
        logger.warning("keyword_fallback DB query failed: %s", exc)
        return {
            "answer": (
                "The AI assistant is temporarily unavailable. "
                "Please try the search bar or browse categories."
            ),
            "tool_cards": [],
            "sources": [],
        }


# ---------------------------------------------------------------------------
# n8n webhook call (with retry via tenacity or manual fallback)
# ---------------------------------------------------------------------------


def _do_call_n8n(message: str, session_id: str, chat_history: list | None) -> dict[str, Any]:
    """
    Single attempt to call n8n. Raises on any network/HTTP error.
    """
    prompt = build_chat_history_prompt(message, chat_history)
    payload = {
        "message": prompt,
        "sessionId": session_id or "anonymous",
        "chatInput": prompt,  # some n8n workflows use this key
    }

    logger.debug("Calling n8n webhook sessionId=%s", session_id)

    response = requests.post(
        N8N_WEBHOOK_URL,
        json=payload,
        headers={"Content-Type": "application/json"},
        timeout=N8N_TIMEOUT,
    )
    response.raise_for_status()

    try:
        raw = response.json()
    except ValueError:
        raw = response.text

    return parse_n8n_response(raw)


# ── Build the retrying wrapper conditionally ─────────────────────────────────
if _TENACITY_AVAILABLE:
    @retry(
        retry=retry_if_exception_type((requests.Timeout, requests.ConnectionError)),
        stop=stop_after_attempt(N8N_MAX_RETRIES),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        reraise=True,  # else tenacity raises RetryError, which call_n8n can't map to N8NUnavailableError → 500s instead of fallback
    )
    def _call_n8n_with_retry(
        message: str, session_id: str, chat_history: list | None
    ) -> dict[str, Any]:
        return _do_call_n8n(message, session_id, chat_history)

else:
    # Manual retry loop if tenacity is not installed
    def _call_n8n_with_retry(  # type: ignore[misc]
        message: str, session_id: str, chat_history: list | None
    ) -> dict[str, Any]:
        last_exc: Exception | None = None
        for attempt in range(1, N8N_MAX_RETRIES + 1):
            try:
                return _do_call_n8n(message, session_id, chat_history)
            except (requests.Timeout, requests.ConnectionError) as exc:
                last_exc = exc
                wait = 2 ** (attempt - 1)
                logger.warning(
                    "n8n attempt %d/%d failed (%s). Retrying in %ds…",
                    attempt,
                    N8N_MAX_RETRIES,
                    exc,
                    wait,
                )
                import time
                time.sleep(wait)
        raise last_exc  # type: ignore[misc]


def call_n8n(
    message: str,
    session_id: str,
    chat_history: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """
    Public interface: call n8n with full retry logic.

    Raises:
        N8NUnavailableError — if all retries are exhausted (Timeout/ConnectionError),
                              or the webhook answers 4xx/5xx (dead/expired workflow).
        N8NResponseParseError — if the response cannot be parsed.
    """
    try:
        return _call_n8n_with_retry(message, session_id, chat_history)
    except (requests.Timeout, requests.ConnectionError) as exc:
        logger.error(
            "n8n unavailable after %d attempts: %s", N8N_MAX_RETRIES, exc
        )
        raise N8NUnavailableError(
            f"n8n webhook unreachable after {N8N_MAX_RETRIES} attempts: {exc}"
        ) from exc
    except requests.HTTPError as exc:
        # A 404/410 means the workflow was deleted; 5xx means it's broken. Either way the
        # agent is unavailable, so callers should use the local keyword fallback, not 503.
        logger.error("n8n webhook returned an HTTP error: %s", exc)
        raise N8NUnavailableError(f"n8n webhook error: {exc}") from exc


# ---------------------------------------------------------------------------
# Stop-words for keyword extraction
# ---------------------------------------------------------------------------
_STOP_WORDS = frozenset(
    {
        "the", "and", "for", "with", "that", "this", "are", "can", "what",
        "best", "some", "give", "show", "list", "find", "need", "want",
        "tool", "tools", "model", "models", "help", "use", "using",
    }
)
