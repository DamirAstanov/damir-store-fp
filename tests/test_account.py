"""Tests for the customer account page and delivery addresses.

AI assistance (CS50x): written with Claude (Anthropic), reviewed by the developer.
"""

import pytest

ADDRESS = {
    "label": "Home",
    "country": "Kazakhstan",
    "city": "Almaty",
    "street": "Abay Avenue",
    "building": "10",
    "apartment": "",
    "postal_code": "050000",
}


def addresses_of(db, customer_id=None):
    if customer_id is None:
        return db.execute("SELECT * FROM addresses ORDER BY id").fetchall()
    return db.execute(
        "SELECT * FROM addresses WHERE customer_id = ? ORDER BY id", (customer_id,)
    ).fetchall()


def customer_id(db, login):
    return db.execute("SELECT id FROM customers WHERE login = ?", (login,)).fetchone()[0]


@pytest.fixture
def logged_in(auth):
    auth.register()
    return auth


@pytest.fixture
def other_customers_address(auth, db):
    """Create an address that belongs to "other", then log in as "damir"."""
    auth.register(login="other", email="other@example.com", phone="+442079460000")
    auth.post("/account/addresses", {**ADDRESS, "label": "Other's home"})
    auth.logout()
    auth.register()
    return addresses_of(db, customer_id(db, "other"))[0]


# Account page

def test_account_page_shows_profile(logged_in, client):
    response = client.get("/account")
    page = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Hello, Damir" in page
    assert "Damir Astanov" in page
    assert "damir@example.com" in page
    assert "+15551234567" in page
    assert "May 17, 2000" in page
    assert "$0.00" in page
    assert "/account/addresses" in page
    assert "Log out" in page


def test_account_page_never_shows_password_hash(logged_in, client, db):
    password_hash = db.execute("SELECT password_hash FROM customers").fetchone()[0]

    assert password_hash.encode() not in client.get("/account").data


# Create, edit and delete

def test_add_address(logged_in, client, db):
    response = logged_in.post("/account/addresses", ADDRESS)

    assert response.status_code == 302
    rows = addresses_of(db)
    assert len(rows) == 1
    assert rows[0]["customer_id"] == customer_id(db, "damir")
    assert rows[0]["city"] == "Almaty"
    assert rows[0]["apartment"] is None

    page = client.get("/account/addresses").get_data(as_text=True)
    assert "Abay Avenue 10" in page
    assert "Address added." in page


def test_add_address_ignores_customer_id_from_form(logged_in, db):
    other_id = 999

    logged_in.post("/account/addresses", {**ADDRESS, "customer_id": other_id})

    assert addresses_of(db)[0]["customer_id"] == customer_id(db, "damir")


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"city": " "}, b"Enter a city."),
        ({"label": ""}, b"Enter a name for this address"),
        ({"building": "1" * 21}, b"Use at most 20 characters."),
    ],
)
def test_add_invalid_address(logged_in, db, overrides, message):
    response = logged_in.post("/account/addresses", {**ADDRESS, **overrides})

    assert response.status_code == 400
    assert message in response.data
    assert addresses_of(db) == []


def test_edit_address(logged_in, db):
    logged_in.post("/account/addresses", ADDRESS)
    address_id = addresses_of(db)[0]["id"]

    response = logged_in.post(
        f"/account/addresses/{address_id}/edit",
        {**ADDRESS, "label": "Office", "apartment": "5"},
    )

    assert response.status_code == 302
    row = addresses_of(db)[0]
    assert row["label"] == "Office"
    assert row["apartment"] == "5"


def test_edit_address_with_invalid_data_keeps_old_values(logged_in, db):
    logged_in.post("/account/addresses", ADDRESS)
    address_id = addresses_of(db)[0]["id"]

    response = logged_in.post(f"/account/addresses/{address_id}/edit", {**ADDRESS, "city": ""})

    assert response.status_code == 400
    assert b"Enter a city." in response.data
    assert addresses_of(db)[0]["city"] == "Almaty"


def test_delete_address(logged_in, db):
    logged_in.post("/account/addresses", ADDRESS)
    address_id = addresses_of(db)[0]["id"]

    response = logged_in.post(f"/account/addresses/{address_id}/delete")

    assert response.status_code == 302
    assert addresses_of(db) == []


def test_missing_address_returns_404(logged_in):
    assert logged_in.post("/account/addresses/999/edit", ADDRESS).status_code == 404
    assert logged_in.post("/account/addresses/999/delete").status_code == 404


# Another customer's address

def test_other_customers_address_is_not_listed(other_customers_address, client):
    assert b"Other&#39;s home" not in client.get("/account/addresses").data


@pytest.mark.parametrize("form", [ADDRESS, {**ADDRESS, "city": ""}])
def test_cannot_edit_other_customers_address(auth, db, other_customers_address, form):
    address_id = other_customers_address["id"]

    response = auth.post(f"/account/addresses/{address_id}/edit", {**form, "label": "Stolen"})

    assert response.status_code == 404
    assert addresses_of(db)[0]["label"] == "Other's home"


def test_cannot_delete_other_customers_address(auth, db, other_customers_address):
    response = auth.post(f"/account/addresses/{other_customers_address['id']}/delete")

    assert response.status_code == 404
    assert len(addresses_of(db)) == 1


# Access and CSRF

@pytest.mark.parametrize(
    "url",
    ["/account/addresses", "/account/addresses/1/edit", "/account/addresses/1/delete"],
)
def test_address_actions_require_login(auth, db, url):
    response = auth.post(url, ADDRESS)

    assert response.status_code == 302
    assert response.headers["Location"] == "/login"
    assert addresses_of(db) == []


def test_add_address_without_csrf_token_is_rejected(logged_in, client, db):
    response = client.post("/account/addresses", data=ADDRESS)

    assert response.status_code == 400
    assert addresses_of(db) == []


# Public pages still work

@pytest.mark.parametrize(
    "url",
    ["/", "/about", "/catalog", "/search?q=bowl", "/login", "/register"],
)
def test_public_pages_open(client, url):
    assert client.get(url).status_code == 200


def test_header_links_point_to_account_routes(client):
    page = client.get("/").get_data(as_text=True)

    assert 'href="/account"' in page
    assert 'href="/login"' in page
    assert 'href="/register"' in page
