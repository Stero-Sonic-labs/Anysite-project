"""
tests/test_assistant_cap.py
===========================
A visitor may ask twice; then the endpoint answers 429 with a sign-in offer instead of a
silent refusal. These tests hold that contract for the widget and the /agent page.
"""
import pytest


@pytest.fixture(scope="module")
def flask_app():
    from app import app as _app
    _app.config["TESTING"] = True
    _app.config["RATELIMIT_ENABLED"] = True
    yield _app
    _app.config["RATELIMIT_ENABLED"] = False


def test_guest_limit_is_two_and_accounts_keep_ten(flask_app):
    from flask_login import login_user
    from app import _assistant_limit
    from models import User, db
    from werkzeug.security import generate_password_hash
    import uuid

    with flask_app.test_request_context("/"):
        assert _assistant_limit() == "2 per minute; 2 per day"

    name = f"cap{uuid.uuid4().hex[:6]}"
    with flask_app.app_context():
        user = User(username=name, email=f"{name}@example.com",
                    password_hash=generate_password_hash("x"), email_verified=True)
        db.session.add(user)
        db.session.commit()
        user_id = user.id

    with flask_app.test_request_context("/"):
        login_user(db.session.get(User, user_id))
        assert _assistant_limit() == "10 per minute; 10 per day"

    with flask_app.app_context():
        db.session.query(User).filter(User.id == user_id).delete(synchronize_session=False)
        db.session.commit()


def test_third_anonymous_ask_offers_sign_in(flask_app, monkeypatch):
    import app as app_module

    # Keep the LLM out of the test: the cap, not the answer, is what is being checked.
    monkeypatch.setattr(
        "rag_assistant.answer_question",
        lambda message, session_id="": {
            "answer": "Use a video editor.",
            "steps": ["1. CapCut: import your clips."],
            "tool_cards": [{"name": "CapCut", "pricing": "Freemium", "website": "https://capcut.com"}],
            "sources": [],
            "fallback": False,
        },
    )
    app_module.limiter.reset()

    with flask_app.test_client() as client:
        first = client.post("/api/chat", json={"message": "edit my video"})
        second = client.post("/api/chat", json={"message": "edit my video"})
        third = client.post("/api/chat", json={"message": "edit my video"})

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.get_json()["tool_cards"], "the widget needs cards to render"

    assert third.status_code == 429
    body = third.get_json()
    assert body["error"] == "login_required"
    assert body["login_url"].startswith("/login")
    assert "free questions" in body["message"]
