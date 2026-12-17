"""Application package with the create_app application factory."""

from flask import Flask

from config import Config

from app.db import close_db

from app.routes.catalog import bp as catalog_bp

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
    app.register_blueprint(catalog_bp)

    return app
