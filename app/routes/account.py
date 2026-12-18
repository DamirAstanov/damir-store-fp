"""Customer account and delivery address routes.

AI assistance (CS50x): written with Claude (Anthropic), reviewed by the developer.
"""

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from app.helpers import login_required
from app.services import account as account_service

bp = Blueprint("account", __name__, url_prefix="/account")


@bp.get("")
@login_required
def index():
    return render_template("account/index.html")


@bp.get("/addresses")
@login_required
def addresses():
    return _render_addresses()


@bp.post("/addresses")
@login_required
def add_address():
    errors, values = account_service.add_address(g.customer["id"], request.form)

    if errors:
        return _render_addresses(
            active_form="new", errors=errors, values=values, status=400
        )

    flash("Address added.", "success")
    return redirect(url_for("account.addresses"))


@bp.post("/addresses/<int:address_id>/edit")
@login_required
def edit_address(address_id):
    found, errors, values = account_service.update_address(
        g.customer["id"], address_id, request.form
    )

    # 404 for another customer's address too: the response does not confirm
    # that an address with this id exists.
    if not found:
        abort(404)

    if errors:
        return _render_addresses(
            active_form=address_id, errors=errors, values=values, status=400
        )

    flash("Address updated.", "success")
    return redirect(url_for("account.addresses"))


@bp.post("/addresses/<int:address_id>/delete")
@login_required
def delete_address(address_id):
    if not account_service.delete_address(g.customer["id"], address_id):
        abort(404)

    flash("Address deleted.", "success")
    return redirect(url_for("account.addresses"))


def _render_addresses(active_form=None, errors=None, values=None, status=200):
    """Render the address page.

    active_form is "new" or an address id: the form that failed validation.
    It is opened and filled with the submitted values and error messages.
    """
    return render_template(
        "account/addresses.html",
        addresses=account_service.list_addresses(g.customer["id"]),
        active_form=active_form,
        errors=errors or {},
        values=values or {},
    ), status
