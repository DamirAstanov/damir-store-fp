"""Shared pytest fixtures.

Each test gets a new SQLite file in a temporary folder, created from
schema.sql, so tests never touch instance/shop.db.

AI assistance (CS50x): written with Claude (Anthropic), reviewed by the developer.
"""

import secrets
import sqlite3

import pytest

from app import create_app
from config import BASE_DIR

VALID_CUSTOMER = {
    "name": "Damir",
    "surname": "Astanov",
    "birth_date": "2000-05-17",
    "login": "damir",
    "email": "damir@example.com",
    "phone": "+1 555 123 4567",
    "password": "correct-horse",
    "confirmation": "correct-horse",
}


@pytest.fixture
def app(tmp_path):
    database = tmp_path / "test.db"

    connection = sqlite3.connect(database)
    connection.executescript((BASE_DIR / "schema.sql").read_text(encoding="utf-8"))
    connection.close()

    return create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret-key",
        "DATABASE": database,
    })


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db(app):
    """A separate connection for checking what the application stored."""
    connection = sqlite3.connect(app.config["DATABASE"])
    connection.row_factory = sqlite3.Row
    yield connection
    connection.close()


class AuthActions:
    """Helpers that submit the auth forms with a valid CSRF token."""

    def __init__(self, client):
        self.client = client

    def csrf_token(self):
        """Return the session's CSRF token, adding one if the session has none.

        A page with a form does the same through csrf_token() in the template;
        test_csrf_token_is_rendered_in_forms checks that part.
        """
        with self.client.session_transaction() as session:
            return session.setdefault("csrf_token", secrets.token_urlsafe(32))

    def post(self, url, data=None, **kwargs):
        form = {"csrf_token": self.csrf_token(), **(data or {})}
        return self.client.post(url, data=form, **kwargs)

    def register(self, **overrides):
        return self.post("/register", {**VALID_CUSTOMER, **overrides})

    def login(self, identifier="damir", password="correct-horse"):
        return self.post("/login", {"identifier": identifier, "password": password})

    def logout(self):
        return self.post("/logout")


@pytest.fixture
def auth(client):
    return AuthActions(client)
