"""Application configuration."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Absolute path to the project root, independent of the working directory.
BASE_DIR = Path(__file__).resolve().parent

# Existing environment variables take precedence over values from .env.
load_dotenv(BASE_DIR / ".env")


class Config:
    """Default settings shared by every application instance."""

    SECRET_KEY = os.environ.get("SECRET_KEY")
    DATABASE = BASE_DIR / "instance" / "shop.db"
    TESTING = False
    # Safe default; enable locally with `flask run --debug`.
    DEBUG = False
    # The browser does not send the session cookie with forms submitted
    # from other sites. This is a second line of defence against CSRF.
    SESSION_COOKIE_SAMESITE = "Lax"
