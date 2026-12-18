"""SQL queries for DamirBank: customers.balance and wallet_transactions.

The balance is stored twice: as customers.balance and as the sum of the
customer's wallet_transactions. Functions here change only one of them;
services/wallet.py always calls both inside one transaction.

AI assistance (CS50x): written with Claude (Anthropic), reviewed by the developer.
"""

from app.db import get_db

HISTORY_LIMIT = 50


def get_balance(customer_id):
    """Return the customer's balance in cents."""
    return get_db().execute(
        "SELECT balance FROM customers WHERE id = ?",
        (customer_id,)
    ).fetchone()["balance"]


def change_balance(customer_id, amount):
    """Add amount cents to the balance; a negative amount subtracts.

    "balance = balance + ?" is calculated by SQLite inside the UPDATE, so it
    uses the current value even if another request changed it a moment ago.
    The CHECK (balance >= 0) constraint rejects a change below zero.
    """
    get_db().execute(
        "UPDATE customers SET balance = balance + ? WHERE id = ?",
        (amount, customer_id)
    )


def insert_transaction(customer_id, amount, transaction_type, order_id=None):
    """Record a deposit, purchase or refund in the wallet history."""
    get_db().execute(
        """
        INSERT INTO wallet_transactions (customer_id, order_id, amount, type)
        VALUES (?, ?, ?, ?)
        """,
        (customer_id, order_id, amount, transaction_type)
    )


def list_transactions(customer_id, limit=HISTORY_LIMIT):
    """Return the customer's latest transactions, newest first."""
    return get_db().execute(
        """
        SELECT id, order_id, amount, type, created_at
        FROM wallet_transactions
        WHERE customer_id = ?
        ORDER BY created_at DESC, id DESC
        LIMIT ?
        """,
        (customer_id, limit)
    ).fetchall()
