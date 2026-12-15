"""
tests/test_admin_access.py
==========================
decorators.admin_required reads current_user.is_admin, and the column did not exist — every
admin page returned 403 for everyone. These tests hold the gate and the toggle in place.
"""
import uuid

import pytest
from werkzeug.security import generate_password_hash


@pytest.fixture(scope="module")
def flask_app():
    from app import app as _app
    _app.config["TESTING"] = True
    _app.config["RATELIMIT_ENABLED"] = False
    yield _app


@pytest.fixture()
def people(flask_app):
    from models import User, db

    tag = uuid.uuid4().hex[:6]
    made = {}
    with flask_app.app_context():
        for role, is_admin in (("admin", True), ("plain", False)):
            name = f"{role}_{tag}"
            user = User(
                username=name,
                email=f"{name}@example.com",
                password_hash=generate_password_hash("Str0ngPass!23"),
                email_verified=True,
                is_admin=is_admin,
            )
            db.session.add(user)
        db.session.commit()
        for role in ("admin", "plain"):
            made[role] = User.query.filter_by(username=f"{role}_{tag}").first().id
    yield made
    with flask_app.app_context():
        from models import User, db
        User.query.filter(User.username.like(f"%_{tag}")).delete(synchronize_session=False)
        db.session.commit()


def db_session(flask_app):
    from models import db
    return db.session


def _login(client, flask_app, user_id: str) -> None:
    from models import User
    with flask_app.app_context():
        username = db_session(flask_app).get(User, user_id).username
    client.post("/login", data={"username": username, "password": "Str0ngPass!23"})


def test_anonymous_is_sent_to_login(flask_app):
    with flask_app.test_client() as client:
        assert client.get("/admin/").status_code == 302


def test_plain_user_is_forbidden(flask_app, people):
    with flask_app.test_client() as client:
        _login(client, flask_app, people["plain"])
        assert client.get("/admin/").status_code == 403


def test_admin_sees_dashboard_and_users(flask_app, people):
    with flask_app.test_client() as client:
        _login(client, flask_app, people["admin"])
        assert client.get("/admin/").status_code == 200
        listing = client.get("/admin/users")
        assert listing.status_code == 200
        assert b"Users (" in listing.data


def test_toggle_promotes_and_self_demotion_is_refused(flask_app, people):
    from models import User

    with flask_app.test_client() as client:
        _login(client, flask_app, people["admin"])
        client.post(f"/admin/users/{people['plain']}/toggle-admin")
        with flask_app.app_context():
            assert db_session(flask_app).get(User, people["plain"]).is_admin is True

        client.post(f"/admin/users/{people['admin']}/toggle-admin")
        with flask_app.app_context():
            assert db_session(flask_app).get(User, people["admin"]).is_admin is True  # guard held
