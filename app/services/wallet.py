"""DamirBank virtual wallet: balance, top-ups and history.

No real money is involved. A top-up simply adds the requested amount.

AI assistance (CS50x): written with Claude (Anthropic), reviewed by the developer.
"""

import re

from app.db import get_db
from app.repositories import wallet

MIN_DEPOSIT = 100        # $1.00
MAX_DEPOSIT = 100_000    # $1,000.00
QUICK_AMOUNTS = (1_000, 2_500, 5_000, 10_000)   # Buttons: $10, $25, $50, $100

# Whole dollars with up to two decimal places: "25", "25.5", "25.50".
AMOUNT_PATTERN = re.compile(r"(\d{1,7})(?:\.(\d{1,2}))?")


class WalletError(Exception):
    """A wallet operation that cannot be done, with a message for the customer."""


def get_wallet(customer_id):
    """Return the balance in cents and the latest transactions."""
    return {
        "balance": wallet.get_balance(customer_id),
        "transactions": wallet.list_transactions(customer_id),
    }


def deposit(customer_id, amount_text):
    """Top up the balance by an amount the customer typed in dollars.

    Return the amount in cents. Raise WalletError for an invalid amount.
    """
    amount = parse_dollars(amount_text)

    if amount < MIN_DEPOSIT:
        raise WalletError("The minimum top-up is $1.00.")
    if amount > MAX_DEPOSIT:
        raise WalletError("The maximum top-up is $1,000.00.")

    # Both writes succeed together or neither is saved, so the balance
    # always equals the sum of the transaction history.
    with get_db():
        wallet.change_balance(customer_id, amount)
        wallet.insert_transaction(customer_id, amount, "deposit")

    return amount


def parse_dollars(text):
    """Convert "12.5" to 1250 cents without floating-point numbers.

    float("0.29") * 100 is 28.999999999999996, so the dollars and cents
    parts are converted separately as integers instead.
    """
    text = (text or "").strip().removeprefix("$")
    match = AMOUNT_PATTERN.fullmatch(text)

    if match is None:
        raise WalletError("Enter an amount in dollars, for example 25 or 25.50.")

    dollars, cents = match.groups()
    # "5" after the decimal point means 50 cents, so pad it on the right.
    return int(dollars) * 100 + int((cents or "0").ljust(2, "0"))
