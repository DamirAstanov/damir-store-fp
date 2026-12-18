"""DamirBank virtual wallet routes.

AI assistance (CS50x): written with Claude (Anthropic), reviewed by the developer.
"""

from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from app.helpers import format_cents, login_required
from app.services import wallet as wallet_service
from app.services.wallet import WalletError

bp = Blueprint("wallet", __name__, url_prefix="/wallet")


@bp.get("")
@login_required
def index():
    return _render_wallet()


@bp.post("/deposit")
@login_required
def deposit():
    amount_text = request.form.get("amount", "")

    try:
        amount = wallet_service.deposit(g.customer["id"], amount_text)
    except WalletError as error:
        return _render_wallet(error=str(error), amount_text=amount_text, status=400)

    flash(f"{format_cents(amount)} added to your DamirBank balance.", "success")
    # Redirect after POST, so refreshing the page does not repeat the top-up.
    return redirect(url_for("wallet.index"))


def _render_wallet(error=None, amount_text="", status=200):
    return render_template(
        "wallet/index.html",
        wallet=wallet_service.get_wallet(g.customer["id"]),
        quick_amounts=wallet_service.QUICK_AMOUNTS,
        error=error,
        amount_text=amount_text,
    ), status
