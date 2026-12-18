"""Customer registration and authentication.

AI assistance (CS50x): written with Claude (Anthropic), reviewed by the developer.
"""

import re
import sqlite3
from datetime import date
from functools import cache

from werkzeug.security import check_password_hash, generate_password_hash

from app.db import get_db
from app.repositories import customers

NAME_MAX_LENGTH = 50
EMAIL_MAX_LENGTH = 254
PASSWORD_MIN_LENGTH = 8
# Hashing very long passwords wastes server time without adding security.
PASSWORD_MAX_LENGTH = 128
EARLIEST_BIRTH_DATE = date(1900, 1, 1)

# Lowercase letters, digits, dots and underscores. A login has no "@",
# so the login form can tell a login from an email address.
LOGIN_PATTERN = re.compile(r"[a-z0-9_.]{3,30}")
# A practical check, not the full email standard: text@domain.tld, no spaces.
EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
# Optional "+" and 7 to 15 digits, the international (E.164) phone length.
PHONE_PATTERN = re.compile(r"\+?\d{7,15}")
# Characters people type to format a phone number; removed before saving.
PHONE_SEPARATORS = re.compile(r"[\s\-().]")

UNIQUE_FIELDS = ("login", "email", "phone")
TAKEN_MESSAGES = {
    "login": "This login is already taken.",
    "email": "An account with this email already exists.",
    "phone": "An account with this phone number already exists.",
}


def register_customer(form):
    """Validate the registration form and create a customer.

    Return (customer_id, errors, values). On success errors is empty.
    On failure customer_id is None, errors maps field names to messages,
    and values holds the cleaned input to show in the form again.
    Passwords are never returned.
    """
    values, errors = _clean_registration(form)

    if not errors:
        taken = customers.find_taken_fields(
            values["login"], values["email"], values["phone"]
        )
        for field in UNIQUE_FIELDS:
            if taken[field]:
                errors[field] = TAKEN_MESSAGES[field]

    if errors:
        return None, errors, values

    customer = {
        **values,
        "password_hash": generate_password_hash(form.get("password", "")),
    }
    db = get_db()

    try:
        # "with db" commits on success and rolls back on an exception.
        with db:
            customer_id = customers.insert_customer(customer)
    except sqlite3.IntegrityError as error:
        # Another request may register the same value between the check
        # above and this INSERT. The UNIQUE constraint still stops it.
        field = _unique_field(error)
        if field is None:
            raise
        return None, {field: TAKEN_MESSAGES[field]}, values

    return customer_id, {}, values


def authenticate(identifier, password):
    """Return the customer id for a valid login or email and password, else None."""
    identifier = identifier.strip().lower()
    row = customers.get_credentials(identifier) if identifier else None

    if row is None:
        # Checking a dummy hash makes a wrong login take as long as a
        # wrong password, so response times do not reveal which accounts exist.
        check_password_hash(_dummy_hash(), password)
        return None

    if check_password_hash(row["password_hash"], password):
        return row["id"]

    return None


def _clean_registration(form):
    """Normalize the registration form and return (values, errors)."""
    values = {
        "name": form.get("name", "").strip(),
        "surname": form.get("surname", "").strip(),
        "birth_date": form.get("birth_date", "").strip(),
        "login": form.get("login", "").strip().lower(),
        "email": form.get("email", "").strip().lower(),
        "phone": PHONE_SEPARATORS.sub("", form.get("phone", "")),
    }
    password = form.get("password", "")
    confirmation = form.get("confirmation", "")
    errors = {}

    for field, label in (("name", "first name"), ("surname", "last name")):
        if not values[field]:
            errors[field] = f"Enter your {label}."
        elif len(values[field]) > NAME_MAX_LENGTH:
            errors[field] = f"Use at most {NAME_MAX_LENGTH} characters."

    birth_date = _parse_date(values["birth_date"])
    if birth_date is None:
        errors["birth_date"] = "Enter your date of birth."
    elif not EARLIEST_BIRTH_DATE <= birth_date <= date.today():
        errors["birth_date"] = "Enter a real date of birth."
    else:
        values["birth_date"] = birth_date.isoformat()

    if not LOGIN_PATTERN.fullmatch(values["login"]):
        errors["login"] = "Use 3 to 30 letters, digits, dots or underscores."

    if (
        len(values["email"]) > EMAIL_MAX_LENGTH
        or not EMAIL_PATTERN.fullmatch(values["email"])
    ):
        errors["email"] = "Enter a valid email address."

    if not PHONE_PATTERN.fullmatch(values["phone"]):
        errors["phone"] = "Enter a phone number with 7 to 15 digits."

    if len(password) < PASSWORD_MIN_LENGTH:
        errors["password"] = f"Use at least {PASSWORD_MIN_LENGTH} characters."
    elif len(password) > PASSWORD_MAX_LENGTH:
        errors["password"] = f"Use at most {PASSWORD_MAX_LENGTH} characters."
    elif password != confirmation:
        errors["confirmation"] = "Passwords do not match."

    return values, errors


def _parse_date(value):
    """Return a date for a "YYYY-MM-DD" string, or None if it is not valid."""
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _unique_field(error):
    """Return the customers column named in a UNIQUE violation, or None."""
    message = str(error)

    if "UNIQUE constraint failed" not in message:
        return None

    for field in UNIQUE_FIELDS:
        if f"customers.{field}" in message:
            return field

    return None


@cache
def _dummy_hash():
    """Return a password hash that matches no real password. Computed once."""
    return generate_password_hash("dummy-password-for-timing")
