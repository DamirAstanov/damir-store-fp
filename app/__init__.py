"""Application package with the create_app application factory."""

from flask import Flask

from config import Config

from app.db import close_db
from app.helpers import check_csrf, csrf_token, format_cents, format_date

from app.routes.account import bp as account_bp
from app.routes.auth import bp as auth_bp
from app.routes.cart import bp as cart_bp
from app.routes.catalog import bp as catalog_bp
from app.routes.orders import bp as orders_bp
from app.routes.wallet import bp as wallet_bp

def create_app(test_config=None):
    """Create and configure a Flask application instance.

    test_config is an optional dictionary that overrides default settings.
    """
    app = Flask(__name__)
    app.config.from_object(Config)

    if test_config is not None:
        app.config.update(test_config)

    # Checked after the override so that tests can supply their own key.
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("SECRET_KEY is not set. Add it to the .env file.")

    app.teardown_appcontext(close_db)

    # Every POST request must carry the session's CSRF token.
    app.before_request(check_csrf)
    app.add_template_global(csrf_token)
    app.add_template_filter(format_date, "date")
    app.add_template_filter(format_cents, "cents")

    app.register_blueprint(catalog_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(account_bp)
    app.register_blueprint(cart_bp)
    app.register_blueprint(wallet_bp)
    app.register_blueprint(orders_bp)

    return app
