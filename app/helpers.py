"""Reusable utility functions: CSRF protection, login_required and filters.

AI assistance (CS50x): written with Claude (Anthropic), reviewed by the developer.
"""

import hmac
import secrets
from datetime import date
from functools import wraps

from flask import abort, g, redirect, request, session, url_for

CSRF_SESSION_KEY = "csrf_token"
CSRF_FORM_FIELD = "csrf_token"

# Methods that change data on the server and therefore need a CSRF token.
UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def csrf_token():
    """Return the CSRF token of the current session, creating it on first use.

    Templates call this function to put the token into a hidden form field.
    """
    token = session.get(CSRF_SESSION_KEY)

    if token is None:
        token = secrets.token_urlsafe(32)
        session[CSRF_SESSION_KEY] = token

    return token


def check_csrf():
    """Reject a data-changing request whose form token does not match the session.

    Another site can make the browser submit a form to DamirStore, and the
    browser attaches the session cookie. That site cannot read the token,
    so its forged request fails here.
    """
    if request.method not in UNSAFE_METHODS:
        return

    expected = session.get(CSRF_SESSION_KEY, "")
    submitted = request.form.get(CSRF_FORM_FIELD, "")

    # compare_digest takes the same time for any mismatch, so the token
    # cannot be guessed character by character from response times.
    if not expected or not hmac.compare_digest(
        expected.encode(), submitted.encode()
    ):
        abort(400, description="The form has expired. Reload the page and try again.")


def login_required(view):
    """Redirect anonymous visitors to the login page before running the view."""

    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.customer is None:
            # Only a GET page can be reopened after login; a POST cannot.
            next_url = request.path if request.method == "GET" else None
            return redirect(url_for("auth.login", next=next_url))

        return view(*args, **kwargs)

    return wrapped_view


def is_safe_redirect(url):
    """Allow only paths on this site as a redirect target after login.

    "//evil.com" and "/\\evil.com" start with a slash but lead to another site.
    """
    return (
        bool(url)
        and url.startswith("/")
        and not url.startswith("//")
        and not url.startswith("/\\")
    )


def format_date(value):
    """Format an ISO date or timestamp such as "2026-12-18" as "December 18, 2026"."""
    if not value:
        return ""

    day = date.fromisoformat(value[:10])
    return f"{day:%B} {day.day}, {day.year}"


def format_cents(value):
    """Format an amount in cents as dollars, for example 1299 as "$12.99"."""
    return f"${value / 100:,.2f}"
