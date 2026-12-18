"""Shopping cart routes: a small JSON API used by static/js/cart.js.

Every route returns the whole cart, so the page can redraw the cart panel
and the header counter from one response.

AI assistance (CS50x): written with Claude (Anthropic), reviewed by the developer.
"""

from functools import wraps

from flask import Blueprint, g, jsonify, request, url_for

from app.helpers import format_cents
from app.services import cart as cart_service
from app.services.cart import CartError

bp = Blueprint("cart", __name__, url_prefix="/cart")


def customer_required(view):
    """Like login_required, but answers JavaScript with JSON instead of a redirect."""

    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.customer is None:
            return jsonify(error="Log in to use your cart."), 401

        return view(*args, **kwargs)

    return wrapped_view


@bp.get("")
@customer_required
def view_cart():
    return jsonify(cart=_cart_json())


@bp.post("/add")
@customer_required
def add():
    return _change_cart(
        cart_service.add_item,
        request.form.get("product_id"),
        request.form.get("quantity", "1"),
    )


@bp.post("/update")
@customer_required
def update():
    return _change_cart(
        cart_service.update_item,
        request.form.get("product_id"),
        request.form.get("quantity"),
    )


@bp.post("/remove")
@customer_required
def remove():
    return _change_cart(cart_service.remove_item, request.form.get("product_id"))


def _change_cart(action, *args):
    """Run a cart service function for the logged-in customer and answer with the cart.

    The customer id comes from the session, never from the request.
    """
    try:
        action(g.customer["id"], *args)
    except CartError as error:
        return jsonify(error=error.message, cart=_cart_json()), error.status

    return jsonify(cart=_cart_json())


def _cart_json():
    """Turn the service result into JSON with links and formatted prices."""
    cart = cart_service.get_cart(g.customer["id"])
    items = []

    for item in cart["items"]:
        image_url = item["image_url"]
        items.append({
            **item,
            "image_url": url_for("static", filename=image_url) if image_url else None,
            "url": url_for("catalog.product", product_id=item["product_id"]),
            "unit_price_display": format_cents(item["unit_price"]),
            "line_total_display": format_cents(item["line_total"]),
        })

    return {
        "items": items,
        "count": cart["count"],
        "subtotal": cart["subtotal"],
        "subtotal_display": format_cents(cart["subtotal"]),
    }
