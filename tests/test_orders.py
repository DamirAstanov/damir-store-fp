"""Tests for checkout, order placement and order history.

AI assistance (CS50x): written with Claude (Anthropic), reviewed by the developer.
"""

import sqlite3

import pytest

from app.repositories import orders as orders_repository

ADDRESS = {
    "label": "Home",
    "country": "Kazakhstan",
    "city": "Almaty",
    "street": "Abay Avenue",
    "building": "10",
    "apartment": "25",
    "postal_code": "050000",
}
OTHER_CUSTOMER = {"login": "other", "email": "other@example.com", "phone": "+442079460000"}


@pytest.fixture
def products(db):
    db.execute("INSERT INTO categories (id, name) VALUES (1, 'Toys')")
    db.executemany(
        """
        INSERT INTO products (id, category_id, sku, name, price, cost_price, stock)
        VALUES (?, 1, ?, ?, ?, ?, ?)
        """,
        [
            (1, "BALL", "Rubber Ball", 899, 300, 5),
            (2, "ROPE", "Rope Toy", 1299, 450, 10),
        ],
    )
    db.commit()


@pytest.fixture
def buyer(auth, db, products):
    """A logged-in customer with $100, one address and 2 balls + 1 rope in the cart.

    The cart total is 2 * 899 + 1299 = 3097 cents.
    """
    auth.register()
    auth.post("/account/addresses", ADDRESS)
    auth.post("/wallet/deposit", {"amount": "100"})
    auth.post("/cart/add", {"product_id": 1, "quantity": 2})
    auth.post("/cart/add", {"product_id": 2, "quantity": 1})
    auth.address_id = db.execute("SELECT id FROM addresses").fetchone()[0]
    return auth


def place_order(buyer, **overrides):
    form = {"address_id": buyer.address_id, "payment_method": "wallet", **overrides}
    return buyer.post("/checkout", form)


def snapshot(db):
    """Everything checkout may change, to prove that a failure changes nothing."""
    return {
        "orders": db.execute("SELECT COUNT(*) FROM orders").fetchone()[0],
        "order_items": db.execute("SELECT COUNT(*) FROM order_items").fetchone()[0],
        "payments": db.execute("SELECT COUNT(*) FROM payments").fetchone()[0],
        "stock": db.execute("SELECT id, stock FROM products ORDER BY id").fetchall(),
        "cart": db.execute("SELECT product_id, quantity FROM cart_items ORDER BY id").fetchall(),
        "balance": db.execute("SELECT balance FROM customers WHERE login = 'damir'").fetchone()[0],
        "wallet": db.execute("SELECT COUNT(*) FROM wallet_transactions").fetchone()[0],
    }


def balance_matches_history(db, login="damir"):
    row = db.execute(
        """
        SELECT c.balance, COALESCE(SUM(t.amount), 0) AS history
        FROM customers AS c
        LEFT JOIN wallet_transactions AS t ON t.customer_id = c.id
        WHERE c.login = ?
        GROUP BY c.id
        """,
        (login,),
    ).fetchone()
    return row["balance"] == row["history"]


# Checkout page

def test_checkout_page_shows_summary(buyer, client):
    page = client.get("/checkout").get_data(as_text=True)

    assert "Rubber Ball" in page
    assert "$30.97" in page
    assert "Abay Avenue 10, apt. 25" in page
    assert "Balance: $100.00" in page
    assert "Place order and pay $30.97" in page


def test_checkout_with_empty_cart_redirects(auth, client):
    auth.register()

    response = client.get("/checkout")

    assert response.status_code == 302
    assert response.headers["Location"] == "/catalog"


def test_checkout_requires_login(client):
    response = client.get("/checkout")

    assert response.status_code == 302
    assert response.headers["Location"].startswith("/login")


def test_checkout_page_warns_about_low_balance(buyer, client, db):
    # 2 * 899 + 9 * 1299 = 13489 cents, more than the $100 balance.
    db.execute("UPDATE cart_items SET quantity = 9 WHERE product_id = 2")
    db.commit()

    page = client.get("/checkout").get_data(as_text=True)

    assert "Your balance is $34.89 short." in page
    assert "disabled>" in page


# Successful order

def test_place_order(buyer, db):
    response = place_order(buyer)

    order = db.execute("SELECT * FROM orders").fetchone()
    assert response.status_code == 302
    assert response.headers["Location"] == f"/orders/{order['id']}"

    assert order["status"] == "processing"
    assert order["total_amount"] == 3097
    assert order["shipping_address"] == "Abay Avenue 10, apt. 25\n050000 Almaty\nKazakhstan"
    assert order["recipient_name"] == "Damir Astanov"
    assert order["recipient_phone"] == "+15551234567"

    items = db.execute(
        "SELECT product_id, product_name, product_sku, quantity, unit_price, unit_cost"
        " FROM order_items ORDER BY product_id"
    ).fetchall()
    assert [tuple(row) for row in items] == [
        (1, "Rubber Ball", "BALL", 2, 899, 300),
        (2, "Rope Toy", "ROPE", 1, 1299, 450),
    ]


def test_place_order_updates_stock_payment_wallet_and_cart(buyer, db):
    place_order(buyer)
    order_id = db.execute("SELECT id FROM orders").fetchone()[0]

    stock = db.execute("SELECT id, stock FROM products ORDER BY id").fetchall()
    assert [tuple(row) for row in stock] == [(1, 3), (2, 9)]

    payment = db.execute("SELECT order_id, method, amount, status FROM payments").fetchone()
    assert tuple(payment) == (order_id, "wallet", 3097, "paid")

    purchase = db.execute(
        "SELECT amount, type, order_id FROM wallet_transactions WHERE type = 'purchase'"
    ).fetchone()
    assert tuple(purchase) == (-3097, "purchase", order_id)
    assert snapshot(db)["balance"] == 10000 - 3097
    assert balance_matches_history(db)

    assert snapshot(db)["cart"] == []


def test_order_uses_current_price(buyer, db):
    db.execute("UPDATE products SET price = 1000 WHERE id = 1")
    db.commit()

    place_order(buyer)

    assert db.execute("SELECT total_amount FROM orders").fetchone()[0] == 2 * 1000 + 1299


def test_order_snapshot_survives_product_and_address_changes(buyer, client, db):
    place_order(buyer)
    order_id = db.execute("SELECT id FROM orders").fetchone()[0]
    db.execute("UPDATE products SET name = 'Renamed', price = 5 WHERE id = 1")
    db.execute("DELETE FROM addresses")
    db.commit()

    page = client.get(f"/orders/{order_id}").get_data(as_text=True)

    assert "Rubber Ball" in page
    assert "Renamed" not in page
    assert "$8.99 × 2" in page
    assert "Abay Avenue 10, apt. 25" in page


def test_second_submit_does_not_create_second_order(buyer, db):
    place_order(buyer)

    response = place_order(buyer)

    assert response.status_code == 400
    assert b"Your cart is empty." in response.data
    assert snapshot(db)["orders"] == 1
    assert snapshot(db)["balance"] == 10000 - 3097


# Refusals: each one must leave every table unchanged

@pytest.mark.parametrize(
    ("change", "message"),
    [
        ("UPDATE customers SET balance = 3000", b"Not enough money in DamirBank. Top up $0.97 more."),
        ("UPDATE products SET stock = 1 WHERE id = 1", b"Only 1 of Rubber Ball left."),
        ("UPDATE products SET stock = 0 WHERE id = 2", b"Rope Toy is out of stock."),
        ("UPDATE products SET is_active = 0 WHERE id = 2", b"Rope Toy is no longer available."),
        ("UPDATE categories SET is_active = 0", b"is no longer available."),
    ],
)
def test_refused_order_changes_nothing(buyer, db, change, message):
    # The customer opened checkout, then something changed before they paid.
    db.execute(change)
    db.commit()
    before = snapshot(db)

    response = place_order(buyer)

    assert response.status_code == 400
    assert message in response.data
    assert snapshot(db) == before


@pytest.mark.parametrize(
    ("form", "message"),
    [
        ({"address_id": "999"}, b"Choose one of your saved delivery addresses."),
        ({"address_id": ""}, b"Choose a delivery address."),
        ({"payment_method": "card"}, b"Choose a payment method."),
        ({"payment_method": ""}, b"Choose a payment method."),
    ],
)
def test_invalid_checkout_form_changes_nothing(buyer, db, form, message):
    before = snapshot(db)

    response = place_order(buyer, **form)

    assert response.status_code == 400
    assert message in response.data
    assert snapshot(db) == before


def test_cannot_ship_to_other_customers_address(buyer, auth, db):
    auth.logout()
    auth.register(**OTHER_CUSTOMER)
    auth.post("/account/addresses", {**ADDRESS, "label": "Other's home"})
    other_address = db.execute("SELECT id FROM addresses WHERE label = ?", ("Other's home",)).fetchone()[0]
    auth.logout()
    auth.login()
    before = snapshot(db)

    response = place_order(buyer, address_id=other_address)

    assert response.status_code == 400
    assert snapshot(db) == before


def test_failure_in_the_middle_rolls_back_everything(buyer, db, monkeypatch):
    # The order and its items are already inserted and stock is reduced
    # when the payment fails. All of it must be undone.
    def broken_payment(*args):
        raise sqlite3.OperationalError("disk I/O error")

    monkeypatch.setattr(orders_repository, "insert_payment", broken_payment)
    before = snapshot(db)

    with pytest.raises(sqlite3.OperationalError):
        place_order(buyer)

    assert snapshot(db) == before


def test_checkout_without_csrf_token_is_rejected(buyer, client, db):
    before = snapshot(db)

    response = client.post("/checkout", data={"address_id": buyer.address_id, "payment_method": "wallet"})

    assert response.status_code == 400
    assert snapshot(db) == before


def test_guest_cannot_place_order(auth, db):
    response = auth.post("/checkout", {"address_id": 1, "payment_method": "wallet"})

    assert response.status_code == 302
    assert db.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0


# Order history

def test_orders_page_lists_orders(buyer, client, db):
    place_order(buyer)
    order_id = db.execute("SELECT id FROM orders").fetchone()[0]

    page = client.get("/orders").get_data(as_text=True)

    assert f"Order #{order_id}" in page
    assert "3 items" in page
    assert "Processing" in page
    assert "$30.97" in page


def test_orders_page_when_empty(auth, client):
    auth.register()

    assert "No orders yet." in client.get("/orders").get_data(as_text=True)


def test_order_detail(buyer, client, db):
    place_order(buyer)
    order_id = db.execute("SELECT id FROM orders").fetchone()[0]

    response = client.get(f"/orders/{order_id}")
    page = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Thank you! Your order" in page
    assert "Rope Toy" in page
    assert "DamirBank" in page
    assert "Paid" in page


def test_cannot_see_other_customers_orders(buyer, auth, client, db):
    place_order(buyer)
    order_id = db.execute("SELECT id FROM orders").fetchone()[0]
    auth.logout()
    auth.register(**OTHER_CUSTOMER)

    assert client.get(f"/orders/{order_id}").status_code == 404
    assert "No orders yet." in client.get("/orders").get_data(as_text=True)


def test_missing_order_returns_404(buyer, client):
    assert client.get("/orders/999").status_code == 404


def test_order_links_use_order_pages(buyer, client):
    page = client.get("/").get_data(as_text=True)

    assert 'href="/orders"' in page
    assert 'href="/checkout"' in page
