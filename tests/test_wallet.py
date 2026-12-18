"""Tests for the DamirBank wallet page, top-ups and history.

AI assistance (CS50x): written with Claude (Anthropic), reviewed by the developer.
"""

import sqlite3

import pytest

from app.repositories import wallet as wallet_repository
from app.services.wallet import WalletError, parse_dollars


@pytest.fixture
def customer(auth):
    auth.register()
    return auth


def balance_of(db, login="damir"):
    return db.execute("SELECT balance FROM customers WHERE login = ?", (login,)).fetchone()[0]


def transactions_of(db, login="damir"):
    return db.execute(
        """
        SELECT t.amount, t.type, t.order_id
        FROM wallet_transactions AS t
        JOIN customers AS c ON c.id = t.customer_id
        WHERE c.login = ?
        ORDER BY t.id
        """,
        (login,),
    ).fetchall()


def assert_balance_matches_history(db, login="damir"):
    """The invariant of DamirBank: balance == sum of the transaction history."""
    history_total = sum(row["amount"] for row in transactions_of(db, login))
    assert balance_of(db, login) == history_total


def deposit(customer, amount):
    return customer.post("/wallet/deposit", {"amount": amount})


# Converting dollars to cents

@pytest.mark.parametrize(
    ("text", "cents"),
    [
        ("25", 2500),
        ("25.5", 2550),
        ("25.50", 2550),
        ("0.29", 29),
        ("$10", 1000),
        (" 7.05 ", 705),
    ],
)
def test_parse_dollars(text, cents):
    assert parse_dollars(text) == cents


@pytest.mark.parametrize("text", ["", "abc", "-5", "1e3", "2.505", "1,000", "10.", ".5"])
def test_parse_dollars_rejects_invalid_text(text):
    with pytest.raises(WalletError):
        parse_dollars(text)


# Wallet page

def test_wallet_page_shows_balance_and_empty_history(customer, client):
    response = client.get("/wallet")
    page = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "$0.00" in page
    assert "No transactions yet." in page


def test_wallet_requires_login(client):
    response = client.get("/wallet")

    assert response.status_code == 302
    assert response.headers["Location"] == "/login?next=/wallet"


def test_deposit_requires_login(auth, db):
    response = deposit(auth, "25")

    assert response.status_code == 302
    assert db.execute("SELECT COUNT(*) FROM wallet_transactions").fetchone()[0] == 0


# Top-ups

def test_deposit_adds_balance_and_history(customer, client, db):
    response = deposit(customer, "25.50")

    assert response.status_code == 302
    assert response.headers["Location"] == "/wallet"
    assert balance_of(db) == 2550
    assert [tuple(row) for row in transactions_of(db)] == [(2550, "deposit", None)]
    assert_balance_matches_history(db)

    page = client.get("/wallet").get_data(as_text=True)
    assert "$25.50 added to your DamirBank balance." in page
    assert "+$25.50" in page
    assert "Top-up" in page


def test_repeated_deposits_are_allowed(customer, db):
    for amount in ["10", "25", "1.29"]:
        deposit(customer, amount)

    assert balance_of(db) == 1000 + 2500 + 129
    assert len(transactions_of(db)) == 3
    assert_balance_matches_history(db)


def test_quick_amount_buttons_send_whole_dollars(customer, client):
    page = client.get("/wallet").get_data(as_text=True)

    for value in ["10", "25", "50", "100"]:
        assert f'name="amount" value="{value}"' in page


@pytest.mark.parametrize(
    ("amount", "message"),
    [
        ("abc", "Enter an amount in dollars"),
        ("0", "The minimum top-up is $1.00."),
        ("0.99", "The minimum top-up is $1.00."),
        ("1000.01", "The maximum top-up is $1,000.00."),
        ("-50", "Enter an amount in dollars"),
    ],
)
def test_invalid_deposit_changes_nothing(customer, db, amount, message):
    response = deposit(customer, amount)

    assert response.status_code == 400
    assert message in response.get_data(as_text=True)
    assert balance_of(db) == 0
    assert transactions_of(db) == []


def test_deposit_limits_are_inclusive(customer, db):
    assert deposit(customer, "1").status_code == 302
    assert deposit(customer, "1000").status_code == 302
    assert balance_of(db) == 100_100


def test_customer_id_from_form_is_ignored(customer, auth, db):
    auth.logout()
    auth.register(login="other", email="other@example.com", phone="+442079460000")
    auth.post("/wallet/deposit", {"amount": "40", "customer_id": "1"})

    assert balance_of(db, "damir") == 0
    assert balance_of(db, "other") == 4000


def test_deposit_without_csrf_token_is_rejected(customer, client, db):
    response = client.post("/wallet/deposit", data={"amount": "25"})

    assert response.status_code == 400
    assert balance_of(db) == 0


# Separate wallets and atomic writes

def test_history_shows_only_own_transactions(auth, client, db):
    auth.register(login="other", email="other@example.com", phone="+442079460000")
    deposit(auth, "77")
    auth.logout()
    auth.register()

    page = client.get("/wallet").get_data(as_text=True)

    assert "$77.00" not in page
    assert "No transactions yet." in page


def test_failed_history_insert_rolls_back_balance(customer, db, monkeypatch):
    # If the second write fails, the first one must be undone as well.
    def broken_insert(*args, **kwargs):
        raise sqlite3.OperationalError("disk I/O error")

    monkeypatch.setattr(wallet_repository, "insert_transaction", broken_insert)

    with pytest.raises(sqlite3.OperationalError):
        deposit(customer, "25")

    assert balance_of(db) == 0
    assert transactions_of(db) == []


def test_database_rejects_negative_balance(customer, db):
    # The CHECK (balance >= 0) constraint protects the balance even if the
    # application has a bug.
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("UPDATE customers SET balance = balance - 1 WHERE login = 'damir'")


# Links

def test_wallet_links_use_wallet_page(customer, client):
    assert client.get("/").get_data(as_text=True).count('href="/wallet"') >= 3
    assert 'href="/wallet"' in client.get("/account").get_data(as_text=True)
