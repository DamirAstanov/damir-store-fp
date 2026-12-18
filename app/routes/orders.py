"""Checkout and order history routes.

AI assistance (CS50x): written with Claude (Anthropic), reviewed by the developer.
"""

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from app.helpers import login_required
from app.repositories import orders as orders_repository
from app.services import checkout as checkout_service
from app.services.checkout import CheckoutError

bp = Blueprint("orders", __name__)


@bp.get("/checkout")
@login_required
def checkout():
    summary = checkout_service.get_checkout(g.customer["id"])

    if not summary["lines"]:
        flash("Your cart is empty. Add products before checkout.", "info")
        return redirect(url_for("catalog.catalog"))

    return render_template("orders/checkout.html", checkout=summary, error=None)


@bp.post("/checkout")
@login_required
def place_order():
    address_id = request.form.get("address_id")

    try:
        order_id = checkout_service.place_order(
            g.customer["id"], address_id, request.form.get("payment_method")
        )
    except CheckoutError as error:
        summary = checkout_service.get_checkout(g.customer["id"])
        return render_template(
            "orders/checkout.html",
            checkout=summary,
            error=str(error),
            selected_address=address_id,
        ), 400

    flash(f"Thank you! Your order #{order_id} has been placed.", "success")
    return redirect(url_for("orders.detail", order_id=order_id))


@bp.get("/orders")
@login_required
def index():
    return render_template(
        "orders/index.html",
        orders=orders_repository.list_orders(g.customer["id"]),
    )


@bp.get("/orders/<int:order_id>")
@login_required
def detail(order_id):
    # Filtered by customer: another customer's order looks like a missing one.
    order = orders_repository.get_order(order_id, g.customer["id"])
    if order is None:
        abort(404)

    return render_template(
        "orders/detail.html",
        order=order,
        items=orders_repository.get_order_items(order_id),
        payment_methods=checkout_service.PAYMENT_METHODS,
    )
