"""Tests for registration, login, logout and CSRF protection.

AI assistance (CS50x): written with Claude (Anthropic), reviewed by the developer.
"""

import pytest

from app.repositories import customers
from tests.conftest import VALID_CUSTOMER


def count_customers(db):
    return db.execute("SELECT COUNT(*) FROM customers").fetchone()[0]


def logged_in_id(client):
    with client.session_transaction() as session:
        return session.get("customer_id")


# Registration

def test_register_page_opens(client):
    response = client.get("/register")

    assert response.status_code == 200
    assert b"Create an account" in response.data


def test_register_creates_customer_and_logs_in(auth, client, db):
    response = auth.register(login="Damir", email="Damir@Example.com")

    assert response.status_code == 302
    assert response.headers["Location"] == "/account"

    row = db.execute("SELECT * FROM customers").fetchone()
    assert row["login"] == "damir"
    assert row["email"] == "damir@example.com"
    assert row["phone"] == "+15551234567"
    assert row["balance"] == 0
    assert logged_in_id(client) == row["id"]


def test_register_stores_only_password_hash(auth, db):
    auth.register()

    password_hash = db.execute("SELECT password_hash FROM customers").fetchone()[0]
    assert password_hash != VALID_CUSTOMER["password"]
    assert VALID_CUSTOMER["password"] not in password_hash
    assert password_hash.startswith("scrypt:")


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("login", "DAMIR", b"This login is already taken."),
        ("email", "DAMIR@example.com", b"An account with this email already exists."),
        ("phone", "+1 (555) 123-4567", b"An account with this phone number already exists."),
    ],
)
def test_register_rejects_duplicates(auth, client, db, field, value, message):
    auth.register()
    auth.logout()

    unique_values = {
        "login": "other",
        "email": "other@example.com",
        "phone": "+44 20 7946 0000",
    }
    response = auth.register(**{**unique_values, field: value})

    assert response.status_code == 400
    assert message in response.data
    assert count_customers(db) == 1
    assert logged_in_id(client) is None


def test_register_handles_unique_violation_without_500(auth, db, monkeypatch):
    # Simulate a second request that registered the same login after our check.
    auth.register()
    auth.logout()
    monkeypatch.setattr(
        customers,
        "find_taken_fields",
        lambda *args: {"login": 0, "email": 0, "phone": 0},
    )

    response = auth.register(email="other@example.com", phone="+442079460000")

    assert response.status_code == 400
    assert b"This login is already taken." in response.data
    assert count_customers(db) == 1


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"name": "  "}, b"Enter your first name."),
        ({"surname": ""}, b"Enter your last name."),
        ({"birth_date": "not-a-date"}, b"Enter your date of birth."),
        ({"birth_date": "2999-01-01"}, b"Enter a real date of birth."),
        ({"login": "da"}, b"Use 3 to 30 letters"),
        ({"login": "damir@home"}, b"Use 3 to 30 letters"),
        ({"email": "damir.example.com"}, b"Enter a valid email address."),
        ({"phone": "12-34"}, b"Enter a phone number with 7 to 15 digits."),
        ({"password": "short", "confirmation": "short"}, b"Use at least 8 characters."),
        ({"confirmation": "different-password"}, b"Passwords do not match."),
    ],
)
def test_register_rejects_invalid_data(auth, db, overrides, message):
    response = auth.register(**overrides)

    assert response.status_code == 400
    assert message in response.data
    assert count_customers(db) == 0


def test_register_form_keeps_values_but_not_passwords(auth):
    response = auth.register(confirmation="different-password")

    assert b'value="damir@example.com"' in response.data
    assert VALID_CUSTOMER["password"].encode() not in response.data


# Login and logout

@pytest.mark.parametrize("identifier", ["damir", "DAMIR@example.com"])
def test_login_with_login_or_email(auth, client, identifier):
    auth.register()
    auth.logout()

    response = auth.login(identifier=identifier)

    assert response.status_code == 302
    assert response.headers["Location"] == "/account"
    assert logged_in_id(client) is not None


@pytest.mark.parametrize(
    ("identifier", "password"),
    [("damir", "wrong-password"), ("nobody", "correct-horse")],
)
def test_login_failure_does_not_reveal_account(auth, client, identifier, password):
    auth.register()
    auth.logout()

    response = auth.login(identifier=identifier, password=password)

    assert response.status_code == 400
    assert b"Invalid login, email or password." in response.data
    assert logged_in_id(client) is None


def test_login_replaces_previous_session(auth, client):
    auth.register()
    auth.logout()
    with client.session_transaction() as session:
        session["leftover"] = "from before login"

    auth.login()

    with client.session_transaction() as session:
        assert "leftover" not in session


def test_logout_clears_session(auth, client):
    auth.register()

    response = auth.logout()

    assert response.status_code == 302
    assert response.headers["Location"] == "/"
    assert logged_in_id(client) is None


def test_logout_requires_post(auth, client):
    auth.register()

    assert client.get("/logout").status_code == 405
    assert logged_in_id(client) is not None


# Protected pages and redirects

@pytest.mark.parametrize("url", ["/account", "/account/addresses"])
def test_private_pages_require_login(client, url):
    response = client.get(url)

    assert response.status_code == 302
    assert response.headers["Location"].startswith("/login?next=")


def test_login_returns_to_requested_page(auth):
    auth.register()
    auth.logout()

    response = auth.post(
        "/login",
        {"identifier": "damir", "password": "correct-horse", "next": "/account/addresses"},
    )

    assert response.headers["Location"] == "/account/addresses"


@pytest.mark.parametrize("next_url", ["https://evil.example", "//evil.example", "/\\evil.example"])
def test_login_ignores_external_next(auth, next_url):
    auth.register()
    auth.logout()

    response = auth.post(
        "/login",
        {"identifier": "damir", "password": "correct-horse", "next": next_url},
    )

    assert response.headers["Location"] == "/account"


# CSRF

@pytest.mark.parametrize("url", ["/login", "/register"])
def test_csrf_token_is_rendered_in_forms(client, url):
    page = client.get(url).get_data(as_text=True)

    with client.session_transaction() as session:
        token = session["csrf_token"]

    assert f'name="csrf_token" value="{token}"' in page


@pytest.mark.parametrize("token", [None, "wrong-token"])
def test_post_without_valid_csrf_token_is_rejected(client, db, token):
    data = dict(VALID_CUSTOMER)
    if token is not None:
        data["csrf_token"] = token

    response = client.post("/register", data=data)

    assert response.status_code == 400
    assert count_customers(db) == 0


def test_logout_without_csrf_token_keeps_session(auth, client):
    auth.register()

    response = client.post("/logout")

    assert response.status_code == 400
    assert logged_in_id(client) is not None


def test_login_without_csrf_token_is_rejected(auth, client):
    auth.register()
    auth.logout()

    response = client.post("/login", data={"identifier": "damir", "password": "correct-horse"})

    assert response.status_code == 400
    assert logged_in_id(client) is None
