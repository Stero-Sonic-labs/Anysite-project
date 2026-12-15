"""
tests/test_logo_cache.py
========================
Logos used to be pulled straight from Google (and icon.horse as a fallback) once per tool
card, per page. /api/logo now fetches once per domain, caches on disk, and falls back to a
local placeholder — these tests keep that behaviour honest.
"""
import pytest


@pytest.fixture(scope="module")
def flask_app():
    from app import app as _app
    _app.config["TESTING"] = True
    _app.config["RATELIMIT_ENABLED"] = False
    yield _app


@pytest.fixture()
def cache_dirs(flask_app):
    """Track files written by the test so the real instance dir stays clean."""
    from blueprints import api as api_module

    written = []

    def record(path):
        written.append(path)

    yield record

    import os
    for path in written:
        try:
            os.remove(path)
        except OSError:
            pass


def test_valid_domain_is_fetched_once_then_served_from_disk(flask_app, cache_dirs, monkeypatch):
    from blueprints import api as api_module

    calls = []

    def fake_fetch(domain, size):
        calls.append(domain)
        return b"\x89PNG\r\n\x1a\n fake-image-bytes", "image/png"

    monkeypatch.setattr(api_module, "_logo_fetch", fake_fetch)

    with flask_app.test_client() as client:
        first = client.get("/api/logo?d=example-tool.test&s=64")
        assert first.status_code == 200
        assert first.mimetype == "image/png"
        assert "max-age" in first.headers.get("Cache-Control", "")
        assert len(calls) == 1

        cache_dirs(next(
            __import__("pathlib").Path(flask_app.instance_path, "logo_cache").glob("*.png")
        ))

        second = client.get("/api/logo?d=example-tool.test&s=64")
        assert second.status_code == 200
        assert len(calls) == 1, "second view must not touch the upstream service"


def test_bad_domain_redirects_to_local_placeholder(flask_app, monkeypatch):
    from blueprints import api as api_module

    def explode(domain, size):
        raise AssertionError("must not fetch for an invalid domain")

    monkeypatch.setattr(api_module, "_logo_fetch", explode)

    with flask_app.test_client() as client:
        response = client.get("/api/logo?d=../../etc/passwd")
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/static/img/tool-placeholder.svg")
        assert client.get("/api/logo?d=").status_code == 302
        assert client.get("/api/logo?d=example.com&s=9999").status_code == 302


def test_upstream_failure_falls_back_and_is_cached_briefly(flask_app, monkeypatch):
    from blueprints import api as api_module

    def failing_fetch(domain, size):
        raise OSError("upstream down")

    monkeypatch.setattr(api_module, "_logo_fetch", failing_fetch)

    with flask_app.test_client() as client:
        response = client.get("/api/logo?d=offline-tool.test&s=64")
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/static/img/tool-placeholder.svg")
        assert response.headers.get("Cache-Control") == "public, max-age=3600"


def test_templates_use_the_local_logo_endpoint(flask_app):
    with flask_app.test_client() as client:
        page = client.get("/").get_data(as_text=True)
        assert "s2/favicons" not in page
        assert "icon.horse" not in page
        assert "/api/logo?d=" in page or "/static/img/tool-placeholder.svg" in page
