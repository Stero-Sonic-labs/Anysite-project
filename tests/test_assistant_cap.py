"""
tests/test_assistant_cap.py
===========================
A visitor may ask twice a day; the third answer is a sign-in offer rather than another
answer. The count lives in the database, because flask-limiter's in-memory store allowed
four answers and then refused the fifth for the same client.
"""
import uuid

import pytest


@pytest.fixture(scope="module")
def flask_app():
    from app import app as _app
    _app.config["TESTING"] = True
    # Only the database counter is under test here; the burst limiter is covered elsewhere.
    _app.config["RATELIMIT_ENABLED"] = False
    yield _app
    _app.config["RATELIMIT_ENABLED"] = False


@pytest.fixture()
def clean_usage(flask_app):
    from sqlalchemy import text

    from models import db

    def clear():
        with flask_app.app_context():
            db.session.execute(text("delete from assistant_usage where subject like 'ip:%'"))
            db.session.commit()

    clear()
    yield clear
    clear()


@pytest.fixture()
def fake_answer(monkeypatch):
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


def test_guest_gets_two_answers_then_a_sign_in_offer(flask_app, clean_usage, fake_answer):
    with flask_app.test_client() as client:
        first = client.post("/api/chat", json={"message": "edit my video"})
        second = client.post("/api/chat", json={"message": "edit my video"})
        third = client.post("/api/chat", json={"message": "edit my video"})

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.get_json()["tool_cards"], "the panel needs cards to render"

    assert third.status_code == 429
    body = third.get_json()
    assert body["error"] == "login_required"
    assert body["login_url"].startswith("/login")
    assert body["cap"] == 2
    assert "free questions" in body["message"]


def test_counter_is_per_day_and_per_client(flask_app, clean_usage, fake_answer):
    from sqlalchemy import text

    from models import db

    with flask_app.test_client() as client:
        client.post("/api/chat", json={"message": "a"})
        client.post("/api/chat", json={"message": "b"})
        assert client.post("/api/chat", json={"message": "c"}).status_code == 429

    with flask_app.app_context():
        rows = db.session.execute(text("select day, subject, count from assistant_usage")).all()
    assert len(rows) == 1, "one row per day and client"
    assert rows[0][2] == 3, "the refused attempt is counted too"


def test_accounts_keep_ten_a_day(flask_app):
    from flask_login import login_user
    from werkzeug.security import generate_password_hash

    from app import _assistant_daily_cap
    from models import User, db

    name = f"cap{uuid.uuid4().hex[:6]}"
    with flask_app.app_context():
        user = User(username=name, email=f"{name}@example.com",
                    password_hash=generate_password_hash("x"), email_verified=True)
        db.session.add(user)
        db.session.commit()
        user_id = user.id

    with flask_app.test_request_context("/"):
        assert _assistant_daily_cap() == 2
        login_user(db.session.get(User, user_id))
        assert _assistant_daily_cap() == 10

    with flask_app.app_context():
        db.session.query(User).filter(User.id == user_id).delete(synchronize_session=False)
        db.session.commit()
