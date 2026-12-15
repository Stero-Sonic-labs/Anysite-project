"""
tests/test_templates_exist.py
=============================
Eleven templates were referenced by routes but absent, so those pages returned 500 —
the admin panel, every dashboard sub-page, prompt upload, the community composer and the
email-verification pages. These tests fail if a template goes missing again, and render
each affected page for real.
"""
import re
import uuid
from pathlib import Path

import pytest
from werkzeug.security import generate_password_hash

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def flask_app():
    from app import app as _app
    _app.config["TESTING"] = True
    _app.config["RATELIMIT_ENABLED"] = False
    yield _app


@pytest.fixture()
def user(flask_app):
    from models import User, db

    name = f"tpl{uuid.uuid4().hex[:6]}"
    with flask_app.app_context():
        row = User(username=name, email=f"{name}@example.com",
                   password_hash=generate_password_hash("Str0ngPass!23"),
                   email_verified=True, is_admin=True)
        db.session.add(row)
        db.session.commit()
        made = (row.id, row.username)
    yield made
    with flask_app.app_context():
        from models import User, db
        db.session.query(User).filter(User.username == made[1]).delete(synchronize_session=False)
        db.session.commit()


def _client(flask_app, user):
    """Sign in through the session, not through POST /login.

    A real POST depends on rate limits and on the Secure cookie surviving a plain-http
    test client; neither is what these tests are about.
    """
    client = flask_app.test_client()
    with client.session_transaction() as sess:
        sess["_user_id"] = str(user[0])
        sess["_fresh"] = True
    return client


def test_every_render_template_has_a_file():
    """A route naming a template that does not exist is a 500 waiting for its first visitor."""
    template_dir = ROOT / "templates"
    have = {p.name for p in template_dir.glob("*.html")}
    missing = []
    for path in [ROOT / "app.py", *sorted((ROOT / "blueprints").glob("*.py"))]:
        text = path.read_text(encoding="utf-8", errors="replace")
        text = re.sub(r'"""[\s\S]*?"""', "", text)      # ignore docstring examples
        for match in re.finditer(r"render_template\(\s*['\"]([^'\"]+)['\"]", text):
            name = Path(match.group(1)).name
            if name not in have:
                missing.append(f"{path.name} -> {name}")
    assert not missing, "templates referenced but missing: " + ", ".join(missing)


def test_dashboard_pages_render(flask_app, user):
    client = _client(flask_app, user)
    for path in ("/dashboard/", "/dashboard/saved-tools", "/dashboard/saved-prompts",
                 "/dashboard/activities", "/dashboard/notifications", "/dashboard/profile"):
        assert client.get(path).status_code == 200, path


def test_admin_pages_render(flask_app, user):
    from models import Tool

    client = _client(flask_app, user)
    with flask_app.app_context():
        tool_id = Tool.query.first().id if Tool.query.first() else None
    for path in ("/admin/", "/admin/users", "/admin/categories", "/admin/add-tool"):
        assert client.get(path).status_code == 200, path
    if tool_id:
        assert client.get(f"/admin/tools/{tool_id}/edit").status_code == 200


def test_authoring_and_verification_pages_render(flask_app, user):
    client = _client(flask_app, user)
    for path in ("/prompts/upload", "/community/create",
                 "/auth/resend-verification", "/auth/verify-email-required"):
        assert client.get(path).status_code == 200, path
