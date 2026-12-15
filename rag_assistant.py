"""
rag_assistant.py — tool-matching RAG for AnySite Hub.

Pipeline: retrieve candidate tools from the local database by lexical score, then
let an OpenAI-compatible LLM (Qwen via QWEN_BASE_URL/QWEN_API_KEY) pick the tools
and write a step-by-step plan. With no LLM configured the caller still gets the
existing keyword fallback, so the assistant never hard-fails.

Env (LLM_* preferred; QWEN_* still accepted):
  LLM_BASE_URL  — OpenAI-compatible endpoint, e.g.
                  https://token-plan.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1
  LLM_API_KEY   — bearer token (keep it in the platform's secret store, never in git)
  LLM_MODEL     — default qwen-plus
  LLM_TIMEOUT   — seconds per call, default 30
"""
from __future__ import annotations

import json
import logging
import os
import re
from typing import Any

import requests

logger = logging.getLogger(__name__)

_STOPWORDS = frozenset(
    """a an and are as at be been but by can could do does for from get gets give got
    have help how i if in into is it its just like make me my need needs of on or our
    should so some that the their them then there these they this to tool tools up us
    use used using want was way we what when where which who why will with would you
    your""".split()
)

MAX_CANDIDATES = 25

# Tool rows change only on import/redeploy, so keep one copy in the process.
_CACHE: list[dict[str, Any]] | None = None


def reset_cache() -> None:
    global _CACHE
    _CACHE = None


def _tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]{3,}", (text or "").lower()) if t not in _STOPWORDS]


def _load_tools() -> list[dict[str, Any]]:
    global _CACHE
    if _CACHE is None:
        from models import Tool, db

        rows = db.session.execute(
            db.select(
                Tool.id, Tool.name, Tool.short_description, Tool.category,
                Tool.pricing, Tool.website, Tool.logo, Tool.tags,
            )
        ).all()
        _CACHE = [
            {
                "id": r[0], "name": r[1], "short_description": r[2], "category": r[3],
                "pricing": r[4], "website": r[5], "logo": r[6], "tags": r[7] or "",
            }
            for r in rows
        ]
    return _CACHE


def retrieve(query: str, limit: int = MAX_CANDIDATES) -> list[dict[str, Any]]:
    """Rank tools lexically: name beats tags/category beats one-line description."""
    terms = _tokens(query)
    if not terms:
        return []

    scored: list[tuple[int, dict[str, Any]]] = []
    phrase = " ".join(terms)
    for tool in _load_tools():
        name = (tool["name"] or "").lower()
        tags = (tool["tags"] or "").lower()
        category = (tool["category"] or "").lower()
        short = (tool["short_description"] or "").lower()

        score = 0
        for term in terms:
            if term in name:
                score += 3
            if term in tags:
                score += 2
            if term in category:
                score += 2
            if term in short:
                score += 1
        if phrase and (phrase in name or phrase in short):
            score += 3
        if score:
            scored.append((score, tool))

    scored.sort(key=lambda s: (-s[0], len(s[1]["name"] or "")))
    return [t for _, t in scored[:limit]]


def _first_env(*names: str) -> str:
    for name in names:
        value = os.environ.get(name, "").strip()
        if value:
            return value
    return ""


def is_configured() -> bool:
    return bool(_base_url() and _api_key())


def _base_url() -> str:
    return _first_env("LLM_BASE_URL", "QWEN_BASE_URL").rstrip("/")


def _api_key() -> str:
    return _first_env("LLM_API_KEY", "QWEN_API_KEY")


def _model() -> str:
    return _first_env("LLM_MODEL", "QWEN_MODEL") or "qwen-plus"


_SYSTEM_PROMPT = """You are AnySite Hub's tool-matching assistant.

The user describes a task. You get CANDIDATE TOOLS from the site's database. Pick only
tools from that list (exact names) that are actually needed, and explain how to use them.

Rules:
- Use the minimum sufficient set of candidates. Never invent a tool.
- If the workflow needs 3 or more tools, write numbered steps: one action per step, each
  naming exactly one tool, in the order the user should perform them.
- If one tool is enough, still give short numbered steps for using it.
- Be concrete: say what to put in, what to expect out.
- Consider the user's skill level; assume they have never used these tools.

Reply with JSON only:
{"summary": "<2 sentences on the approach>",
 "steps": ["1. <action naming one tool>", "2. ..."],
 "tools": ["<exact candidate name>", ...]}"""


def _candidate_block(candidates: list[dict[str, Any]]) -> str:
    lines = []
    for t in candidates:
        lines.append(
            f"- {t['name']} | {t['category']} | {t['pricing']} | {t['short_description']}"
        )
    return "\n".join(lines)


def _parse_json_reply(text: str) -> dict[str, Any] | None:
    text = (text or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-z]*\n?|```$", "", text.strip(), flags=re.I).strip()
    try:
        return json.loads(text)
    except ValueError:
        pass
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        try:
            return json.loads(text[start : end + 1])
        except ValueError:
            return None
    return None


def _cards_for(names: list[str], candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_name = {c["name"].lower(): c for c in candidates}
    cards = []
    for name in names:
        tool = by_name.get((name or "").lower())
        if not tool:
            continue
        cards.append({
            "name": tool["name"],
            "pricing": tool["pricing"],
            "website": tool["website"],
            "description": tool["short_description"],
            "logo": tool["logo"],
        })
    return cards


def _ask_llm(message: str, candidates: list[dict[str, Any]]) -> dict[str, Any] | None:
    """One completion call. Returns None on any failure so the caller can fall back."""
    payload = {
        "model": _model(),
        "temperature": 0.3,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"USER TASK:\n{message}\n\nCANDIDATE TOOLS:\n{_candidate_block(candidates)}"
                ),
            },
        ],
    }
    try:
        resp = requests.post(
            f"{_base_url()}/chat/completions",
            json=payload,
            headers={
                "Authorization": f"Bearer {_api_key()}",
                "Content-Type": "application/json",
            },
            timeout=int(os.environ.get("LLM_TIMEOUT", os.environ.get("QWEN_TIMEOUT", "30"))),
        )
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
    except Exception as exc:
        logger.warning("LLM call failed, falling back to keyword search: %s", exc)
        return None

    parsed = _parse_json_reply(content)
    if not parsed:
        # Model ignored the JSON contract: keep the prose rather than losing the answer.
        return {"summary": (content or "").strip(), "steps": [], "tools": []}
    return parsed


def _format_answer(summary: str, steps: list[str]) -> str:
    parts = [summary.strip()] if summary and summary.strip() else []
    if steps:
        parts.append("\n".join(s.strip() for s in steps))
    return "\n\n".join(parts).strip()


def _retrieval_only_result(message: str, candidates: list[dict[str, Any]]) -> dict[str, Any]:
    """No LLM key: still answer from the index, but never invent steps."""
    top = candidates[:6]
    names = ", ".join(t["name"] for t in top[:4])
    return {
        "answer": (
            f"Tools that fit **{message}**: {names}.\n\n"
            "*(Semantic search results — add an LLM key for step-by-step guidance.)*"
        ),
        "tool_cards": _cards_for([t["name"] for t in top], candidates),
        "sources": ["AnySite Hub tool database (semantic search)"],
        "fallback": True,
        "steps": [],
    }


def _fallback_result(message: str) -> dict[str, Any]:
    """Guarantee the response contract even if the keyword path omits a key."""
    import agent_client

    result = agent_client.keyword_fallback(message)
    result["fallback"] = True
    result["steps"] = []
    result.setdefault("tool_cards", [])
    result.setdefault("sources", [])
    return result


def answer_question(message: str, session_id: str | None = None) -> dict[str, Any]:
    """Return the chat contract: answer, tool_cards, sources, fallback (+ steps).

    Order: an explicitly configured n8n webhook (opt-in override) -> semantic
    retrieval + LLM plan -> lexical candidates + LLM plan -> keyword fallback.
    """
    import agent_client  # shared fallback lives here
    import retrieval

    message = (message or "").strip()
    if not message:
        return {"answer": "", "tool_cards": [], "sources": [], "fallback": True, "steps": []}

    if os.environ.get("N8N_WEBHOOK_URL"):
        try:
            result = agent_client.call_n8n(message, session_id or "anon")
            result.setdefault("steps", [])
            return result
        except Exception as exc:
            logger.warning("n8n override failed, using built-in assistant: %s", exc)

    candidates = retrieval.search(message) if retrieval.available() else []
    if not candidates:
        candidates = retrieve(message)  # lexical path, works with no keys at all
    if not candidates:
        return _fallback_result(message)
    if not is_configured():
        return _retrieval_only_result(message, candidates)

    parsed = _ask_llm(message, candidates)
    if not parsed:
        return _fallback_result(message)

    steps = [str(s) for s in (parsed.get("steps") or [])]
    cards = _cards_for([str(n) for n in (parsed.get("tools") or [])], candidates)
    if not cards:  # model named nothing recognisable: show what retrieval found
        cards = _cards_for([c["name"] for c in candidates[:5]], candidates)

    return {
        "answer": _format_answer(str(parsed.get("summary") or ""), steps),
        "tool_cards": cards,
        "sources": ["AnySite Hub tool database", "Qwen"],
        "fallback": False,
        "steps": steps,
    }
