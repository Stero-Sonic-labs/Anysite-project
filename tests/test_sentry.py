"""
tests/test_sentry.py
====================
Sentry must stay silent without a DSN, must scrub session material, and must actually
capture a request exception once configured. The capture test uses a local collector and
a dummy DSN, so it proves the Flask integration works without sending anything anywhere.
"""
import pytest


@pytest.fixture(scope="module")
def flask_app():
    from app import app as _app
    _app.config["TESTING"] = True
    _app.config["RATELIMIT_ENABLED"] = False
    yield _app


# Registered at import time: Flask refuses add_url_rule once a request has been handled,
# and in a full run other test modules issue requests first.
def _boom():
    raise RuntimeError("boom")


def register_boom_route():
    from app import app as _app
    if "__test_sentry_boom" not in _app.view_functions:
        _app.add_url_rule("/__test_sentry_boom", "__test_sentry_boom", _boom)


register_boom_route()


def test_disabled_without_dsn(monkeypatch, flask_app):
    import app as app_module

    monkeypatch.delenv("SENTRY_DSN", raising=False)
    assert app_module._sentry_init(flask_app) is False


def test_scrub_removes_session_material():
    import app as app_module

    event = {
        "request": {
            "cookies": "session=secret-value",
            "data": {"password": "Str0ngPass"},
            "query_string": "token=abc",
            "headers": {
                "Authorization": "Bearer secret",
                "Cookie": "session=secret-value",
                "X-Api-Key": "sk-secret",
                "User-Agent": "pytest",
            },
        }
    }
    cleaned = app_module._sentry_scrub(event, None)["request"]

    assert "cookies" not in cleaned
    assert "data" not in cleaned
    assert "query_string" not in cleaned
    assert set(cleaned["headers"]) == {"User-Agent"}


def test_request_exception_is_captured_and_scrubbed(flask_app):
    sentry_sdk = pytest.importorskip("sentry_sdk")
    from sentry_sdk.integrations.flask import FlaskIntegration

    import app as app_module

    events = []

    def collect(event, hint):
        events.append(event)
        return None  # drop it: no network, nothing leaves the test

    sentry_sdk.init(
        dsn="https://public@example.invalid/1",
        integrations=[FlaskIntegration()],
        send_default_pii=False,
        max_request_body_size="never",
        before_send=lambda event, hint: collect(app_module._sentry_scrub(event, hint), hint),
    )

    previous = (flask_app.config["TESTING"], flask_app.config.get("PROPAGATE_EXCEPTIONS"))
    flask_app.config.update(TESTING=False, PROPAGATE_EXCEPTIONS=False)
    try:
        response = flask_app.test_client().get("/__test_sentry_boom")
        sentry_sdk.flush(timeout=5)
    finally:
        flask_app.config.update(TESTING=previous[0], PROPAGATE_EXCEPTIONS=previous[1])
        sentry_sdk.init(dsn=None)

    assert response.status_code == 500
    assert events, "the Flask integration captured nothing"
    values = events[0]["exception"]["values"]
    assert values[-1]["type"] == "RuntimeError"
    assert values[-1]["value"] == "boom"
    assert "cookies" not in (events[0].get("request") or {})
