"""SQL queries for the addresses table.

Every query filters by customer_id, so a customer can never read or change
another customer's address, even with a guessed address id.

AI assistance (CS50x): written with Claude (Anthropic), reviewed by the developer.
"""

from app.db import get_db


def list_addresses(customer_id):
    """Return all addresses of a customer, oldest first."""
    return get_db().execute(
        """
        SELECT
            id,
            label,
            country,
            city,
            street,
            building,
            apartment,
            postal_code
        FROM addresses
        WHERE customer_id = ?
        ORDER BY created_at, id
        """,
        (customer_id,)
    ).fetchall()


def get_address(address_id, customer_id):
    """Return one address of the customer, or None if it is missing or not theirs."""
    return get_db().execute(
        """
        SELECT
            id,
            label,
            country,
            city,
            street,
            building,
            apartment,
            postal_code
        FROM addresses
        WHERE id = ?
            AND customer_id = ?
        """,
        (address_id, customer_id)
    ).fetchone()


def insert_address(customer_id, address):
    """Insert an address for a customer and return the new id."""
    cursor = get_db().execute(
        """
        INSERT INTO addresses (
            customer_id,
            label,
            country,
            city,
            street,
            building,
            apartment,
            postal_code
        )
        VALUES (
            :customer_id,
            :label,
            :country,
            :city,
            :street,
            :building,
            :apartment,
            :postal_code
        )
        """,
        {**address, "customer_id": customer_id}
    )

    return cursor.lastrowid


def update_address(address_id, customer_id, address):
    """Update an address of the customer. Return the number of changed rows: 0 or 1."""
    cursor = get_db().execute(
        """
        UPDATE addresses
        SET
            label = :label,
            country = :country,
            city = :city,
            street = :street,
            building = :building,
            apartment = :apartment,
            postal_code = :postal_code
        WHERE id = :address_id
            AND customer_id = :customer_id
        """,
        {**address, "address_id": address_id, "customer_id": customer_id}
    )

    return cursor.rowcount


def delete_address(address_id, customer_id):
    """Delete an address of the customer. Return the number of deleted rows: 0 or 1."""
    cursor = get_db().execute(
        """
        DELETE FROM addresses
        WHERE id = ?
            AND customer_id = ?
        """,
        (address_id, customer_id)
    )

    return cursor.rowcount
