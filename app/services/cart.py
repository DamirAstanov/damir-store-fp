"""Shopping cart rules: quantities, stock limits and totals.

Adding to the cart does not reserve stock: products.stock is never changed here.
Checkout will check prices and stock again before an order is placed.

AI assistance (CS50x): written with Claude (Anthropic), reviewed by the developer.
"""

from app.db import get_db
from app.repositories import cart


class CartError(Exception):
    """A cart operation that cannot be done, with a message for the customer.

    status is the HTTP status code the route should return.
    """

    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


def get_cart(customer_id):
    """Return the cart items, the number of units and the subtotal in cents.

    Items whose product was hidden stay in the cart so the customer can see
    and remove them, but they do not count towards the subtotal.
    """
    items = []

    for row in cart.get_cart_items(customer_id):
        items.append({
            "product_id": row["product_id"],
            "name": row["name"],
            "image_url": row["image_url"],
            "unit_price": row["price"],
            "quantity": row["quantity"],
            "stock": row["stock"],
            "available": bool(row["is_available"]),
            # Integer cents: 3 * 1299 is exactly 3897, with no rounding errors.
            "line_total": row["price"] * row["quantity"],
        })

    return {
        "items": items,
        "count": sum(item["quantity"] for item in items),
        "subtotal": sum(item["line_total"] for item in items if item["available"]),
    }


def add_item(customer_id, product_id, quantity):
    """Add units of a product, keeping the total in the cart within stock."""
    product_id = _parse_product_id(product_id)
    quantity = _parse_quantity(quantity)

    product = cart.get_available_product(product_id)
    if product is None:
        raise CartError("This product is not available.", 404)

    in_cart = cart.get_quantity(customer_id, product_id) or 0
    if in_cart + quantity > product["stock"]:
        raise CartError(_stock_message(product["stock"], in_cart))

    with get_db():
        cart.add_quantity(customer_id, product_id, quantity)


def update_item(customer_id, product_id, quantity):
    """Set a new quantity for a product that is already in the cart."""
    product_id = _parse_product_id(product_id)
    quantity = _parse_quantity(quantity)

    if cart.get_quantity(customer_id, product_id) is None:
        raise CartError("This product is not in your cart.", 404)

    product = cart.get_available_product(product_id)
    if product is None:
        raise CartError("This product is no longer available. Remove it from your cart.")

    if quantity > product["stock"]:
        raise CartError(_stock_message(product["stock"]))

    with get_db():
        cart.set_quantity(customer_id, product_id, quantity)


def remove_item(customer_id, product_id):
    """Remove a product from the cart."""
    product_id = _parse_product_id(product_id)

    with get_db():
        removed = cart.remove_item(customer_id, product_id)

    if removed == 0:
        raise CartError("This product is not in your cart.", 404)


def _parse_product_id(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        raise CartError("Product not found.", 404)


def _parse_quantity(value):
    """Return the quantity as a positive integer. The form sends it as text."""
    try:
        quantity = int(value)
    except (TypeError, ValueError):
        raise CartError("Enter a whole number for the quantity.")

    if quantity < 1:
        raise CartError("The quantity must be at least 1.")

    return quantity


def _stock_message(stock, in_cart=0):
    if stock == 0:
        return "This product is out of stock."

    message = f"Only {stock} available."
    if in_cart:
        message += f" You already have {in_cart} in your cart."

    return message
