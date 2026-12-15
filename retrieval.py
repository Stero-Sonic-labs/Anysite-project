"""
retrieval.py — the one place semantic search lives.

Vectors live in a small sqlite-vec database next to the app DB. Embeddings come
from an OpenAI-compatible endpoint (Qwen); nothing heavy is imported, so the
process stays in the tens of MB (txtai dragged torch+faiss in and pushed RSS to
~400MB, which does not fit a 512MB free instance).

Callers use `search(query)` and learn nothing else, so moving to pgvector later
is a change to this file only.

Env:
  QWEN_BASE_URL, QWEN_API_KEY  — embeddings endpoint (OpenAI-compatible)
  QWEN_EMBED_MODEL             — default text-embedding-v4
  QWEN_EMBED_DIM               — must match the model, default 1024
  TOOL_VECTORS_PATH            — sqlite-vec file, default instance/tool_vectors.db
"""
from __future__ import annotations

import array
import logging
import os
import sqlite3
import threading
from typing import Any, Callable

logger = logging.getLogger(__name__)

_READY = threading.Event()
_BUILD_LOCK = threading.Lock()  # app.py warms the index in a thread; builds must not race
_BATCH = 16
_MODEL = None


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def dim() -> int:
    try:
        return int(_env("QWEN_EMBED_DIM", "1024"))
    except ValueError:
        return 1024


def vectors_path() -> str:
    return os.environ.get(
        "TOOL_VECTORS_PATH",
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "instance", "tool_vectors.db"),
    )


def provider() -> str:
    """local (default, no key needed) | hosted (OpenAI-compatible endpoint) | off."""
    choice = _env("TOOL_EMBEDDINGS", "local").lower()
    if choice == "off":
        return "off"
    if choice == "hosted":
        base = _env("LLM_BASE_URL") or _env("QWEN_BASE_URL")
        key = _env("LLM_API_KEY") or _env("QWEN_API_KEY")
        return "hosted" if (base and key) else "off"
    return "local"


def available() -> bool:
    """Semantic search works out of the box with the bundled local model."""
    return provider() != "off"


def _local_model():
    """Load the static embedding model once per process (no torch, ~150MB)."""
    global _MODEL
    if _MODEL is None:
        from model2vec import StaticModel

        _MODEL = StaticModel.from_pretrained(_env("TOOL_EMBED_MODEL", "minishlab/potion-base-8M"))
    return _MODEL


def _connect(path: str | None = None) -> sqlite3.Connection:
    import sqlite_vec

    path = path or vectors_path()
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    conn = sqlite3.connect(path)
    conn.enable_load_extension(True)
    sqlite_vec.load(conn)
    conn.enable_load_extension(False)
    return conn


def _embed(texts: list[str], transform: Callable[[list[str]], list[list[float]]] | None = None):
    if transform:
        return transform(texts)
    if provider() == "local":
        return _local_model().encode(texts).tolist()
    import requests

    resp = requests.post(
        f"{_env('QWEN_BASE_URL').rstrip('/')}/embeddings",
        json={"model": _env("QWEN_EMBED_MODEL", "text-embedding-v4"), "input": texts},
        headers={
            "Authorization": f"Bearer {_env('QWEN_API_KEY')}",
            "Content-Type": "application/json",
        },
        timeout=120,
    )
    resp.raise_for_status()
    rows = sorted(resp.json()["data"], key=lambda r: r.get("index", 0))
    return [r["embedding"] for r in rows]


def _pack(vec) -> bytes:
    return array.array("f", [float(x) for x in vec]).tobytes()


def _tool_text(tool: dict[str, Any]) -> str:
    return " | ".join(str(tool.get(k) or "") for k in ("name", "category", "short_description", "tags"))


def _tool_dict(row: Any) -> dict[str, Any]:
    return {
        "id": row[0], "name": row[1], "short_description": row[2], "category": row[3],
        "pricing": row[4], "website": row[5], "logo": row[6], "tags": row[7] or "",
    }


def _load_tools(ids: list[int] | None = None) -> list[dict[str, Any]]:
    from models import Tool, db

    stmt = db.select(
        Tool.id, Tool.name, Tool.short_description, Tool.category,
        Tool.pricing, Tool.website, Tool.logo, Tool.tags,
    )
    if ids is not None:
        stmt = stmt.where(Tool.id.in_(ids))
    return [_tool_dict(r) for r in db.session.execute(stmt).all()]


def build(transform: Callable[[list[str]], list[list[float]]] | None = None, path: str | None = None) -> bool:
    """Index every tool. Returns True when the vector table is populated."""
    with _BUILD_LOCK:
        return _build_locked(transform, path)


def _build_locked(transform, path: str | None) -> bool:
    path = path or vectors_path()
    tools = _load_tools()
    if not tools:
        logger.warning("no tools to index")
        return False

    first = tools[:_BATCH]
    first_vectors = _embed([_tool_text(t) for t in first], transform)
    size = len(first_vectors[0])

    conn = _connect(path)
    with conn:
        # drop/recreate instead of deleting the file: Windows keeps a handle open and a
        # second build (the startup warmer) would fail with "file in use".
        conn.execute("drop table if exists tool_vectors")
        conn.execute("drop table if exists tool_meta")
        conn.execute(f"create virtual table tool_vectors using vec0(embedding float[{size}])")
        conn.execute("create table tool_meta (key text primary key, value text)")
        conn.execute("insert into tool_meta values ('provider', ?)", (provider(),))
        conn.execute("insert into tool_meta values ('model', ?)",
                     (_env("TOOL_EMBED_MODEL", "minishlab/potion-base-8M"),))
        conn.execute("insert into tool_meta values ('dim', ?)", (str(size),))
        conn.executemany(
            "insert into tool_vectors(rowid, embedding) values (?, ?)",
            [(t["id"], _pack(v)) for t, v in zip(first, first_vectors)],
        )

    done = len(first)
    for start in range(_BATCH, len(tools), _BATCH):
        chunk = tools[start : start + _BATCH]
        vectors = _embed([_tool_text(t) for t in chunk], transform)
        with conn:
            conn.executemany(
                "insert into tool_vectors(rowid, embedding) values (?, ?)",
                [(t["id"], _pack(v)) for t, v in zip(chunk, vectors)],
            )
        done += len(chunk)
    conn.close()

    _READY.set()
    logger.info("tool vectors built: %d documents at %s", done, path)
    return True


def ready() -> bool:
    if _READY.is_set():
        return True
    if not available():
        return False
    path = vectors_path()
    if not os.path.exists(path):
        return False
    try:
        conn = _connect(path)
        count = conn.execute("select count(*) from tool_vectors").fetchone()[0]
        conn.close()
    except Exception as exc:
        logger.warning("vector db unusable at %s: %s", path, exc)
        return False
    if count:
        _READY.set()
    return bool(count)


def search(query: str, limit: int = 25) -> list[dict[str, Any]]:
    """Top candidates, or [] when there is no usable index (caller falls back)."""
    query = (query or "").strip()
    if not query or not available() or not ready():
        return []

    try:
        vector = _pack(_embed([query])[0])
        conn = _connect()
        rows = conn.execute(
            "select rowid from tool_vectors where embedding match ? order by distance limit ?",
            (vector, limit),
        ).fetchall()
        conn.close()
    except Exception as exc:
        logger.warning("vector search failed, falling back: %s", exc)
        return []

    ids = [r[0] for r in rows]
    if not ids:
        return []
    by_id = {t["id"]: t for t in _load_tools(ids)}
    return [by_id[i] for i in ids if i in by_id]


def warm_async() -> threading.Thread:
    """Build in the background so startup and health checks never wait on it."""

    def _run() -> None:
        try:
            if ready():
                return
            from app import app

            with app.app_context():
                build()
        except Exception as exc:
            logger.warning("vector index build failed, staying on keyword fallback: %s", exc)

    thread = threading.Thread(target=_run, name="tool-vectors", daemon=True)
    thread.start()
    return thread
