"""SQL queries for the cart_items table.

Every query filters by customer_id, so a customer works only with their own cart.

AI assistance (CS50x): written with Claude (Anthropic), reviewed by the developer.
"""

from app.db import get_db


def get_cart_items(customer_id):
    """Return the customer's cart with current product data, oldest item first.

    Prices and stock come from products at the time of the request,
    never from the moment the item was added.
    """
    return get_db().execute(
        """
        SELECT
            p.id AS product_id,
            p.name,
            p.price,
            p.stock,
            p.is_active = 1 AND c.is_active = 1 AS is_available,
            ci.quantity,
            (
                SELECT image_url
                FROM product_images
                WHERE product_id = p.id
                ORDER BY position
                LIMIT 1
            ) AS image_url
        FROM cart_items AS ci
        JOIN products AS p
            ON p.id = ci.product_id
        JOIN categories AS c
            ON c.id = p.category_id
        WHERE ci.customer_id = ?
        ORDER BY ci.created_at, ci.id
        """,
        (customer_id,)
    ).fetchall()


def get_available_product(product_id):
    """Return the id and stock of a product that can be sold, or None."""
    return get_db().execute(
        """
        SELECT p.id, p.stock
        FROM products AS p
        JOIN categories AS c
            ON c.id = p.category_id
        WHERE p.id = ?
            AND p.is_active = 1
            AND c.is_active = 1
        """,
        (product_id,)
    ).fetchone()


def get_quantity(customer_id, product_id):
    """Return how many units of the product are in the cart, or None."""
    row = get_db().execute(
        """
        SELECT quantity
        FROM cart_items
        WHERE customer_id = ?
            AND product_id = ?
        """,
        (customer_id, product_id)
    ).fetchone()

    return None if row is None else row["quantity"]


def add_quantity(customer_id, product_id, quantity):
    """Add units of a product to the cart.

    UNIQUE (customer_id, product_id) allows one row per product. If the row
    exists, ON CONFLICT increases its quantity instead of inserting a second row.
    """
    get_db().execute(
        """
        INSERT INTO cart_items (customer_id, product_id, quantity)
        VALUES (?, ?, ?)
        ON CONFLICT (customer_id, product_id)
        DO UPDATE SET quantity = quantity + excluded.quantity
        """,
        (customer_id, product_id, quantity)
    )


def set_quantity(customer_id, product_id, quantity):
    """Replace the quantity of a cart item. Return the number of changed rows: 0 or 1."""
    cursor = get_db().execute(
        """
        UPDATE cart_items
        SET quantity = ?
        WHERE customer_id = ?
            AND product_id = ?
        """,
        (quantity, customer_id, product_id)
    )

    return cursor.rowcount


def remove_item(customer_id, product_id):
    """Remove a product from the cart. Return the number of deleted rows: 0 or 1."""
    cursor = get_db().execute(
        """
        DELETE FROM cart_items
        WHERE customer_id = ?
            AND product_id = ?
        """,
        (customer_id, product_id)
    )

    return cursor.rowcount


def clear_cart(customer_id):
    """Remove every item from the customer's cart, after an order is placed."""
    get_db().execute(
        "DELETE FROM cart_items WHERE customer_id = ?",
        (customer_id,)
    )
