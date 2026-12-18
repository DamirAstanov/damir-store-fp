"""Registration, login and logout routes.

AI assistance (CS50x): written with Claude (Anthropic), reviewed by the developer.
"""

from flask import (
    Blueprint,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.helpers import is_safe_redirect
from app.repositories.customers import get_customer_by_id
from app.services import auth as auth_service

bp = Blueprint("auth", __name__)


@bp.before_app_request
def load_logged_in_customer():
    """Put the logged-in customer, or None, into g.customer for every request."""
    customer_id = session.get("customer_id")
    g.customer = None

    if customer_id is not None:
        g.customer = get_customer_by_id(customer_id)

        # The account no longer exists, for example after a database reset.
        if g.customer is None:
            session.clear()


@bp.route("/register", methods=["GET", "POST"])
def register():
    if g.customer is not None:
        return redirect(url_for("account.index"))

    if request.method == "GET":
        return render_template("auth/register.html", errors={}, values={})

    customer_id, errors, values = auth_service.register_customer(request.form)

    if customer_id is None:
        return render_template(
            "auth/register.html", errors=errors, values=values
        ), 400

    _start_session(customer_id)
    flash("Welcome to DamirStore! Your account has been created.", "success")
    return redirect(url_for("account.index"))


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.customer is not None:
        return redirect(url_for("account.index"))

    # The page to return to after login, set by login_required.
    next_url = request.values.get("next", "")

    if request.method == "GET":
        return render_template("auth/login.html", identifier="", next_url=next_url)

    identifier = request.form.get("identifier", "")
    customer_id = auth_service.authenticate(
        identifier, request.form.get("password", "")
    )

    if customer_id is None:
        # One message for an unknown account and a wrong password, so the
        # form does not reveal which logins and emails are registered.
        flash("Invalid login, email or password.", "danger")
        return render_template(
            "auth/login.html", identifier=identifier, next_url=next_url
        ), 400

    _start_session(customer_id)

    if is_safe_redirect(next_url):
        return redirect(next_url)

    return redirect(url_for("account.index"))


@bp.post("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("catalog.index"))


def _start_session(customer_id):
    """Log the customer in with a fresh session.

    Clearing the old session first drops data and the CSRF token that
    existed before login, so they cannot be reused after it (session fixation).
    """
    session.clear()
    session["customer_id"] = customer_id
