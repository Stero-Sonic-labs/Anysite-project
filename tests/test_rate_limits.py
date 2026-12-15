"""
tests/test_rate_limits.py
=========================
The assistant spends the operator's LLM credit, so the cap is per account:
everyone gets 10/day, the usernames/emails in ASSISTANT_POWER_USERS get headroom.
"""
import os
import uuid

import pytest
from flask_login import login_user

from app import _assistant_is_power_user, _assistant_key, _assistant_limit


@pytest.fixture(scope="module")
def flask_app():
    from app import app as _app
    _app.config["TESTING"] = True
    _app.config["RATELIMIT_ENABLED"] = False
    yield _app


@pytest.fixture()
def users(flask_app):
    from models import User, db

    made = {}
    with flask_app.app_context():
        for name in ("power_user_test", "plain_user_test"):
            user = User.query.filter_by(username=name).first()
            if not user:
                user = User(
                    username=name,
                    email=f"{name}@example.com",
                    password_hash="x",
                    email_verified=True,
                )
                db.session.add(user)
                db.session.commit()
            made[name] = user.id
    return made


def test_anonymous_gets_two_then_is_asked_to_sign_in(flask_app):
    """A visitor sees the assistant work twice; the cap is what converts them."""
    with flask_app.test_request_context("/"):
        assert _assistant_limit() == "2 per minute; 2 per day"
        assert _assistant_key().startswith("ip:")


def test_power_user_gets_headroom(flask_app, users):
    from models import User

    with flask_app.test_request_context("/"), \
         pytest.MonkeyPatch.context() as mp:
        mp.setenv("ASSISTANT_POWER_USERS", "POWER_USER_TEST, boss@example.com")
        user = User.query.get(users["power_user_test"])
        login_user(user)
        assert _assistant_is_power_user() is True
        assert _assistant_limit() == "60 per minute; 1000 per day"  # case-insensitive match
        assert _assistant_key() == f"user:{user.id}"


def test_other_logged_in_users_stay_at_ten(flask_app, users):
    from models import User

    with flask_app.test_request_context("/"), pytest.MonkeyPatch.context() as mp:
        mp.setenv("ASSISTANT_POWER_USERS", "power_user_test")
        user = User.query.get(users["plain_user_test"])
        login_user(user)
        assert _assistant_is_power_user() is False
        assert _assistant_limit() == "10 per minute; 10 per day"


def test_empty_env_grants_nobody_headroom(flask_app, users):
    from models import User

    with flask_app.test_request_context("/"), pytest.MonkeyPatch.context() as mp:
        mp.delenv("ASSISTANT_POWER_USERS", raising=False)
        user = User.query.get(users["power_user_test"])
        login_user(user)
        assert _assistant_is_power_user() is False
