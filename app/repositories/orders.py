"""SQL queries for orders, order_items and payments.

AI assistance (CS50x): written with Claude (Anthropic), reviewed by the developer.
"""

from app.db import get_db


# Checkout

def get_checkout_items(customer_id):
    """Return the cart with the product data an order needs to copy.

    sku and cost_price are stored in order_items as a snapshot, so the order
    keeps its purchase-time values even if the product changes later.
    """
    return get_db().execute(
        """
        SELECT
            p.id AS product_id,
            p.name,
            p.sku,
            p.price,
            p.cost_price,
            p.stock,
            p.is_active = 1 AND c.is_active = 1 AS is_available,
            ci.quantity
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


def insert_order(customer_id, total_amount, shipping_address, recipient_name, recipient_phone):
    """Create an order with the default status 'processing'. Return its id."""
    cursor = get_db().execute(
        """
        INSERT INTO orders (
            customer_id,
            total_amount,
            shipping_address,
            recipient_name,
            recipient_phone
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (customer_id, total_amount, shipping_address, recipient_name, recipient_phone)
    )

    return cursor.lastrowid


def insert_order_item(order_id, item):
    """Copy one cart item into the order with its current name, SKU, price and cost."""
    get_db().execute(
        """
        INSERT INTO order_items (
            order_id,
            product_id,
            product_name,
            product_sku,
            quantity,
            unit_price,
            unit_cost
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            order_id,
            item["product_id"],
            item["name"],
            item["sku"],
            item["quantity"],
            item["price"],
            item["cost_price"],
        )
    )


def decrease_stock(product_id, quantity):
    """Take units out of stock. Return 1 on success, 0 if there were not enough.

    "AND stock >= ?" makes the check and the change one statement, so stock
    cannot go below zero even if the earlier check was wrong.
    """
    cursor = get_db().execute(
        """
        UPDATE products
        SET stock = stock - ?
        WHERE id = ?
            AND stock >= ?
        """,
        (quantity, product_id, quantity)
    )

    return cursor.rowcount


def insert_payment(order_id, method, amount):
    """Record a simulated payment with the default status 'paid'."""
    get_db().execute(
        """
        INSERT INTO payments (order_id, method, amount)
        VALUES (?, ?, ?)
        """,
        (order_id, method, amount)
    )


# Order history

def list_orders(customer_id):
    """Return the customer's orders, newest first, with the number of units."""
    return get_db().execute(
        """
        SELECT
            o.id,
            o.total_amount,
            o.status,
            o.created_at,
            SUM(oi.quantity) AS item_count
        FROM orders AS o
        JOIN order_items AS oi
            ON oi.order_id = o.id
        WHERE o.customer_id = ?
        GROUP BY o.id
        ORDER BY o.created_at DESC, o.id DESC
        """,
        (customer_id,)
    ).fetchall()


def get_order(order_id, customer_id):
    """Return an order of this customer with its payment method, or None."""
    return get_db().execute(
        """
        SELECT
            o.id,
            o.total_amount,
            o.status,
            o.shipping_address,
            o.recipient_name,
            o.recipient_phone,
            o.created_at,
            p.method AS payment_method,
            p.status AS payment_status
        FROM orders AS o
        JOIN payments AS p
            ON p.order_id = o.id
        WHERE o.id = ?
            AND o.customer_id = ?
        """,
        (order_id, customer_id)
    ).fetchone()


def get_order_items(order_id):
    """Return the purchase-time snapshot of an order's items.

    The image is looked up from the current product only for display;
    names and prices come from the snapshot.
    """
    return get_db().execute(
        """
        SELECT
            oi.product_id,
            oi.product_name,
            oi.product_sku,
            oi.quantity,
            oi.unit_price,
            oi.unit_price * oi.quantity AS line_total,
            (
                SELECT image_url
                FROM product_images
                WHERE product_id = oi.product_id
                ORDER BY position
                LIMIT 1
            ) AS image_url
        FROM order_items AS oi
        WHERE oi.order_id = ?
        ORDER BY oi.id
        """,
        (order_id,)
    ).fetchall()
