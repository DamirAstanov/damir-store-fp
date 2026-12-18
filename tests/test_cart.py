"""Tests for the shopping cart API and its page elements.

AI assistance (CS50x): written with Claude (Anthropic), reviewed by the developer.
"""

import pytest

OTHER_CUSTOMER = {"login": "other", "email": "other@example.com", "phone": "+442079460000"}


@pytest.fixture
def products(db):
    """Insert a category and three products. Return their ids by name."""
    db.execute("INSERT INTO categories (id, name) VALUES (1, 'Toys'), (2, 'Hidden')")
    db.execute("UPDATE categories SET is_active = 0 WHERE id = 2")
    db.executemany(
        """
        INSERT INTO products (id, category_id, sku, name, price, cost_price, stock, is_active)
        VALUES (?, ?, ?, ?, ?, 100, ?, ?)
        """,
        [
            (1, 1, "BALL", "Rubber Ball", 899, 5, 1),
            (2, 1, "ROPE", "Rope Toy", 1299, 10, 1),
            (3, 1, "GONE", "Old Toy", 500, 10, 0),
            (4, 2, "HIDE", "Hidden Toy", 500, 10, 1),
            (5, 1, "NONE", "Sold Out Toy", 700, 0, 1),
        ],
    )
    db.execute(
        "INSERT INTO product_images (product_id, image_url, position)"
        " VALUES (1, 'images/products/dog-001.jpg', 0)"
    )
    db.commit()
    return {"ball": 1, "rope": 2, "inactive": 3, "hidden_category": 4, "sold_out": 5}


@pytest.fixture
def shopper(auth, products):
    auth.register()
    return auth


def cart_rows(db, login="damir"):
    return db.execute(
        """
        SELECT ci.product_id, ci.quantity
        FROM cart_items AS ci
        JOIN customers AS c ON c.id = ci.customer_id
        WHERE c.login = ?
        ORDER BY ci.product_id
        """,
        (login,),
    ).fetchall()


def add(shopper, product_id, quantity=1):
    return shopper.post("/cart/add", {"product_id": product_id, "quantity": quantity})


# Adding

def test_add_product(shopper, db, products):
    response = add(shopper, products["ball"])
    cart = response.get_json()["cart"]

    assert response.status_code == 200
    assert cart["count"] == 1
    assert cart["subtotal"] == 899
    assert cart["subtotal_display"] == "$8.99"
    item = cart["items"][0]
    assert item["name"] == "Rubber Ball"
    assert item["image_url"] == "/static/images/products/dog-001.jpg"
    assert item["url"] == "/products/1"
    assert [tuple(row) for row in cart_rows(db)] == [(1, 1)]


def test_adding_again_increases_quantity(shopper, db, products):
    add(shopper, products["ball"], 2)
    response = add(shopper, products["ball"], 1)

    assert response.get_json()["cart"]["items"][0]["quantity"] == 3
    assert [tuple(row) for row in cart_rows(db)] == [(1, 3)]


def test_totals_are_calculated_in_cents(shopper, products):
    add(shopper, products["ball"], 3)
    cart = add(shopper, products["rope"], 2).get_json()["cart"]

    assert cart["count"] == 5
    assert cart["subtotal"] == 3 * 899 + 2 * 1299
    assert cart["subtotal_display"] == "$52.95"
    assert [item["line_total"] for item in cart["items"]] == [2697, 2598]


def test_add_does_not_change_stock(shopper, db, products):
    add(shopper, products["ball"], 5)

    assert db.execute("SELECT stock FROM products WHERE id = 1").fetchone()[0] == 5


def test_price_comes_from_database(shopper, db, products):
    add(shopper, products["ball"])
    shopper.post("/cart/add", {"product_id": products["rope"], "price": 1})
    db.execute("UPDATE products SET price = 999 WHERE id = 1")
    db.commit()

    cart = shopper.client.get("/cart").get_json()["cart"]

    assert cart["items"][0]["unit_price"] == 999
    assert cart["items"][1]["unit_price"] == 1299
    assert cart["subtotal"] == 999 + 1299


# Stock and validation

def test_cannot_add_more_than_stock(shopper, db, products):
    response = add(shopper, products["ball"], 6)

    assert response.status_code == 400
    assert response.get_json()["error"] == "Only 5 available."
    assert cart_rows(db) == []


def test_stock_limit_counts_units_already_in_cart(shopper, db, products):
    add(shopper, products["ball"], 4)

    response = add(shopper, products["ball"], 2)

    assert response.status_code == 400
    assert "You already have 4 in your cart." in response.get_json()["error"]
    assert [tuple(row) for row in cart_rows(db)] == [(1, 4)]


def test_cannot_add_sold_out_product(shopper, products):
    response = add(shopper, products["sold_out"])

    assert response.status_code == 400
    assert response.get_json()["error"] == "This product is out of stock."


@pytest.mark.parametrize("name", ["inactive", "hidden_category"])
def test_cannot_add_hidden_product(shopper, db, products, name):
    response = add(shopper, products[name])

    assert response.status_code == 404
    assert cart_rows(db) == []


@pytest.mark.parametrize("product_id", ["999", "abc", ""])
def test_cannot_add_unknown_product(shopper, product_id):
    assert add(shopper, product_id).status_code == 404


@pytest.mark.parametrize("quantity", ["0", "-2", "1.5", "two", ""])
def test_invalid_quantity_is_rejected(shopper, db, products, quantity):
    response = add(shopper, products["ball"], quantity)

    assert response.status_code == 400
    assert cart_rows(db) == []


# Updating and removing

def test_update_quantity(shopper, db, products):
    add(shopper, products["ball"])

    response = shopper.post("/cart/update", {"product_id": products["ball"], "quantity": 4})

    assert response.status_code == 200
    assert response.get_json()["cart"]["subtotal"] == 4 * 899
    assert [tuple(row) for row in cart_rows(db)] == [(1, 4)]


@pytest.mark.parametrize(("quantity", "status"), [("6", 400), ("0", 400), ("x", 400)])
def test_invalid_update_keeps_quantity(shopper, db, products, quantity, status):
    add(shopper, products["ball"], 2)

    response = shopper.post("/cart/update", {"product_id": products["ball"], "quantity": quantity})

    assert response.status_code == status
    assert response.get_json()["cart"]["items"][0]["quantity"] == 2
    assert [tuple(row) for row in cart_rows(db)] == [(1, 2)]


def test_update_product_not_in_cart(shopper, products):
    response = shopper.post("/cart/update", {"product_id": products["ball"], "quantity": 1})

    assert response.status_code == 404


def test_remove_product(shopper, db, products):
    add(shopper, products["ball"])
    add(shopper, products["rope"])

    response = shopper.post("/cart/remove", {"product_id": products["ball"]})

    assert response.status_code == 200
    assert [item["name"] for item in response.get_json()["cart"]["items"]] == ["Rope Toy"]
    assert [tuple(row) for row in cart_rows(db)] == [(2, 1)]


def test_remove_product_not_in_cart(shopper, products):
    assert shopper.post("/cart/remove", {"product_id": products["ball"]}).status_code == 404


def test_hidden_product_stays_in_cart_but_not_in_subtotal(shopper, db, products):
    add(shopper, products["ball"])
    add(shopper, products["rope"])
    db.execute("UPDATE products SET is_active = 0 WHERE id = 1")
    db.commit()

    cart = shopper.client.get("/cart").get_json()["cart"]

    assert [item["available"] for item in cart["items"]] == [False, True]
    assert cart["subtotal"] == 1299
    update = shopper.post("/cart/update", {"product_id": products["ball"], "quantity": 2})
    assert update.status_code == 400
    assert shopper.post("/cart/remove", {"product_id": products["ball"]}).status_code == 200


# Persistence and isolation

def test_cart_is_kept_after_logout_and_login(shopper, db, products):
    add(shopper, products["ball"], 2)
    shopper.logout()

    shopper.login()
    cart = shopper.client.get("/cart").get_json()["cart"]

    assert cart["count"] == 2
    assert [tuple(row) for row in cart_rows(db)] == [(1, 2)]


def test_customers_have_separate_carts(auth, db, products):
    auth.register(**OTHER_CUSTOMER)
    add(auth, products["ball"], 3)
    auth.logout()
    auth.register()

    cart = auth.client.get("/cart").get_json()["cart"]
    update = auth.post("/cart/update", {"product_id": products["ball"], "quantity": 1})
    remove = auth.post("/cart/remove", {"product_id": products["ball"]})

    assert cart["items"] == []
    assert update.status_code == 404
    assert remove.status_code == 404
    assert [tuple(row) for row in cart_rows(db, "other")] == [(1, 3)]


def test_customer_id_from_form_is_ignored(shopper, db, products):
    shopper.post("/cart/add", {"product_id": products["ball"], "customer_id": 999})

    assert [tuple(row) for row in cart_rows(db)] == [(1, 1)]


# Access and CSRF

@pytest.mark.parametrize("url", ["/cart/add", "/cart/update", "/cart/remove"])
def test_guest_cannot_change_cart(auth, db, products, url):
    response = auth.post(url, {"product_id": products["ball"], "quantity": 1})

    assert response.status_code == 401
    assert response.get_json()["error"] == "Log in to use your cart."
    assert db.execute("SELECT COUNT(*) FROM cart_items").fetchone()[0] == 0


def test_guest_cannot_view_cart(client):
    assert client.get("/cart").status_code == 401


def test_cart_change_without_csrf_token_is_rejected(shopper, db, products):
    response = shopper.client.post("/cart/add", data={"product_id": products["ball"]})

    assert response.status_code == 400
    assert cart_rows(db) == []


# Page elements

def test_logged_in_page_has_cart_script_and_token(shopper):
    page = shopper.client.get("/").get_data(as_text=True)

    with shopper.client.session_transaction() as session:
        token = session["csrf_token"]

    assert f'<meta name="csrf-token" content="{token}">' in page
    assert "js/cart.js" in page
    assert 'id="cart-item-template"' in page


def test_guest_sees_login_prompt_in_cart(client, products):
    page = client.get("/products/1").get_data(as_text=True)

    assert "Log in to use your cart." in page
    assert "Log in to add to cart" in page
    assert "js/cart.js" not in page
    assert 'name="csrf-token"' not in page


def test_logged_in_product_page_has_add_button(shopper, products):
    page = shopper.client.get("/products/1").get_data(as_text=True)

    assert 'data-add-to-cart' in page
    assert 'data-product-id="1"' in page
