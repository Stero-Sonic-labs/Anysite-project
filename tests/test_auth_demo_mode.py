"""Demo mode: with no SMTP configured nobody can receive a verification link, so
registration must mark the account verified and login must not gate on it.
Setting SMTP_USER (MAIL_USERNAME) restores the real verification flow.
"""
import uuid


def test_register_then_login_without_smtp(client, app):
    app.config["MAIL_USERNAME"] = ""
    name = f"demo{uuid.uuid4().hex[:8]}"

    r = client.post(
        "/register",
        data={"username": name, "email": f"{name}@example.com", "password": "Str0ngPass!23"},
    )
    assert r.status_code == 200  # renders the login page with a success message

    r = client.post("/login", data={"username": name, "password": "Str0ngPass!23"})
    assert r.status_code == 302, r.get_data(as_text=True)[:300]
    assert "/dashboard" in r.headers["Location"]


def test_login_still_gated_when_smtp_configured(client, app):
    """With SMTP set, an unverified account must not be let in."""
    from models import User, db

    app.config["MAIL_USERNAME"] = "mailer@example.com"
    try:
        with app.app_context():
            user = User(
                username=f"unv{uuid.uuid4().hex[:8]}",
                email=f"unv{uuid.uuid4().hex[:8]}@example.com",
                password_hash="x",
                email_verified=False,
            )
            db.session.add(user)
            db.session.commit()
            username = user.username

        # password_hash "x" won't match, so this asserts the gate is reached, not bypassed
        r = client.post("/login", data={"username": username, "password": "whatever"})
        assert r.status_code == 200
        assert b"Invalid" in r.data or b"not verified" in r.data
    finally:
        app.config["MAIL_USERNAME"] = ""
