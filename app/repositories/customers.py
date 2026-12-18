"""SQL queries for the customers table.

AI assistance (CS50x): written with Claude (Anthropic), reviewed by the developer.
"""

from app.db import get_db


def get_customer_by_id(customer_id):
    """Return the public profile of a customer, without the password hash."""
    return get_db().execute(
        """
        SELECT
            id,
            name,
            surname,
            birth_date,
            login,
            email,
            phone,
            balance,
            created_at
        FROM customers
        WHERE id = ?
        """,
        (customer_id,)
    ).fetchone()


def get_credentials(identifier):
    """Return the id and password hash of the customer with this login or email."""
    return get_db().execute(
        """
        SELECT id, password_hash
        FROM customers
        WHERE login = ?
            OR email = ?
        """,
        (identifier, identifier)
    ).fetchone()


def find_taken_fields(login, email, phone):
    """Return a row with 1 for each value that another customer already uses."""
    return get_db().execute(
        """
        SELECT
            EXISTS (SELECT 1 FROM customers WHERE login = ?) AS login,
            EXISTS (SELECT 1 FROM customers WHERE email = ?) AS email,
            EXISTS (SELECT 1 FROM customers WHERE phone = ?) AS phone
        """,
        (login, email, phone)
    ).fetchone()


def insert_customer(customer):
    """Insert a customer and return the new id.

    customer is a dictionary with the keys used in the VALUES clause.
    """
    cursor = get_db().execute(
        """
        INSERT INTO customers (
            name,
            surname,
            birth_date,
            login,
            email,
            phone,
            password_hash
        )
        VALUES (
            :name,
            :surname,
            :birth_date,
            :login,
            :email,
            :phone,
            :password_hash
        )
        """,
        customer
    )

    return cursor.lastrowid
