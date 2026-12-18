"""Checkout: turn the customer's cart into a paid order.

Placing an order changes six things: orders, order_items, products.stock,
payments, the DamirBank balance with its history, and cart_items. They are
written in one transaction, so a failure at any step leaves the database
exactly as it was.

AI assistance (CS50x): written with Claude (Anthropic), reviewed by the developer.
"""

from app.db import get_db
from app.helpers import format_cents
from app.repositories import addresses, cart, customers, orders, wallet

# Payment methods offered at checkout. Simulated card payments can be added here.
PAYMENT_METHODS = {"wallet": "DamirBank"}


class CheckoutError(Exception):
    """The order cannot be placed, with a message for the customer."""


def get_checkout(customer_id):
    """Return everything the checkout page shows, calculated from current data."""
    items = [_with_line_total(row) for row in orders.get_checkout_items(customer_id)]
    total = sum(item["line_total"] for item in items)
    balance = wallet.get_balance(customer_id)

    # The key is "lines", not "items": in Jinja checkout.items would find
    # the built-in dict.items() method instead of this value.
    return {
        "lines": items,
        "total": total,
        "problems": _find_problems(items),
        "addresses": addresses.list_addresses(customer_id),
        "balance": balance,
        "enough_balance": balance >= total,
        "payment_methods": PAYMENT_METHODS,
    }


def place_order(customer_id, address_id, payment_method):
    """Create a paid order from the cart and return its id.

    Raise CheckoutError if anything is wrong; nothing is saved then.
    """
    if payment_method not in PAYMENT_METHODS:
        raise CheckoutError("Choose a payment method.")

    try:
        address_id = int(address_id)
    except (TypeError, ValueError):
        raise CheckoutError("Choose a delivery address.")

    db = get_db()

    # IMMEDIATE takes the write lock now, before the checks. Another request
    # cannot buy the last unit or spend the balance between our check and
    # our update; it waits until this transaction ends.
    db.execute("BEGIN IMMEDIATE")
    try:
        order_id = _create_order(customer_id, address_id, payment_method)
        db.commit()
    except BaseException:
        db.rollback()
        raise

    return order_id


def _create_order(customer_id, address_id, payment_method):
    """Do all checkout steps. Must run inside the transaction of place_order."""
    address = addresses.get_address(address_id, customer_id)
    if address is None:
        raise CheckoutError("Choose one of your saved delivery addresses.")

    # Read the cart again inside the transaction: prices and stock may have
    # changed since the customer opened the checkout page.
    items = [_with_line_total(row) for row in orders.get_checkout_items(customer_id)]
    if not items:
        raise CheckoutError("Your cart is empty.")

    problems = _find_problems(items)
    if problems:
        raise CheckoutError(" ".join(problems))

    total = sum(item["line_total"] for item in items)
    balance = wallet.get_balance(customer_id)
    if balance < total:
        raise CheckoutError(
            f"Not enough money in DamirBank. Top up {format_cents(total - balance)} more."
        )

    # 1. The order with copies of the address and recipient.
    customer = customers.get_customer_by_id(customer_id)
    order_id = orders.insert_order(
        customer_id,
        total,
        format_address(address),
        f"{customer['name']} {customer['surname']}",
        customer["phone"],
    )

    # 2. Order items and stock.
    for item in items:
        orders.insert_order_item(order_id, item)
        if orders.decrease_stock(item["product_id"], item["quantity"]) == 0:
            raise CheckoutError(f"{item['name']} is out of stock.")

    # 3. Payment and the wallet. The negative amount is a purchase.
    orders.insert_payment(order_id, payment_method, total)
    wallet.change_balance(customer_id, -total)
    wallet.insert_transaction(customer_id, -total, "purchase", order_id)

    # 4. The cart is now an order.
    cart.clear_cart(customer_id)

    return order_id


def format_address(address):
    """Turn an address row into the text stored in the order.

    The order keeps this text even if the customer edits or deletes the address.
    """
    street = f"{address['street']} {address['building']}"
    if address["apartment"]:
        street += f", apt. {address['apartment']}"

    city = address["city"]
    if address["postal_code"]:
        city = f"{address['postal_code']} {city}"

    return "\n".join([street, city, address["country"]])


def _with_line_total(row):
    item = dict(row)
    item["available"] = bool(item.pop("is_available"))
    item["line_total"] = item["price"] * item["quantity"]
    return item


def _find_problems(items):
    """Return a message for every item that cannot be bought as it is."""
    problems = []

    for item in items:
        if not item["available"]:
            problems.append(f"{item['name']} is no longer available.")
        elif item["stock"] == 0:
            problems.append(f"{item['name']} is out of stock.")
        elif item["quantity"] > item["stock"]:
            problems.append(f"Only {item['stock']} of {item['name']} left.")

    return problems
