"""
conftest.py — pytest configuration for AnySite Hub
====================================================
Makes the project root available on sys.path and provides
a shared Flask app fixture for test_agent_route.py.
"""
import sys
import os

# Ensure `import app` and `import agent_client` work from the tests/ directory
sys.path.insert(0, os.path.dirname(__file__))

import pytest


@pytest.fixture(scope="session")
def app():
    """
    Session-scoped Flask app instance with test configuration.
    Used automatically by pytest-flask if a fixture named 'app' is provided here.
    """
    from app import app as flask_app
    flask_app.config.update({
        "TESTING": True,
        "RATELIMIT_ENABLED": False,   # Disable rate limiting during tests
        "WTF_CSRF_ENABLED": False,
        "SQLALCHEMY_DATABASE_URI": os.environ.get(
            "DATABASE_URL",
            flask_app.config.get("SQLALCHEMY_DATABASE_URI", "sqlite:///:memory:")
        ),
    })
    return flask_app


@pytest.fixture()
def client(app):
    """Return a Flask test client."""
    with app.test_client() as c:
        yield c

@pytest.fixture(autouse=True)
def reset_rate_limiter():
    """Clear the assistant counter before each test.

    The limit is keyed on the client address, which is the same for every test, so one
    test's questions would otherwise spend another test's allowance and cause 429s.
    """
    try:
        from app import limiter
        limiter.reset()
    except Exception:
        pass
    yield
